"""
Jobs router for running and querying matching pipelines.
"""
from __future__ import annotations

import io
import uuid
from typing import Annotated

import numpy as np
import pandas as pd
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from matchiq.api.schemas.job import (
    JobAnalyticsResponse,
    JobCreate,
    JobResponse,
    MatchPairResponse,
    ReviewCreate,
)
from matchiq.api.services.dataset_io import load_dataset_df
from matchiq.api.services.runner import _compute_confidence_histogram, run_job_background
from matchiq.db.database import get_db
from matchiq.db.models import Dataset, Job, MatchPair, ReviewLabel

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def _row_to_clean_dict(df: pd.DataFrame | None, rec_id: str) -> dict | None:
    if df is None or rec_id not in df.index:
        return None
    row = df.loc[rec_id]
    if isinstance(row, pd.DataFrame):
        row = row.iloc[0]
    return {str(k): (None if pd.isna(v) else str(v)) for k, v in row.to_dict().items()}


def _enrich_pairs(pairs: list[MatchPair], job: Job, db: Session) -> list[dict]:
    if not pairs:
        return []
    dataset_a = db.query(Dataset).filter(Dataset.id == job.dataset_a_id).first()
    dataset_b = db.query(Dataset).filter(Dataset.id == job.dataset_b_id).first()
    df_a = load_dataset_df(dataset_a)
    df_b = load_dataset_df(dataset_b)

    enriched = []
    for p in pairs:
        enriched.append({
            "id": p.id,
            "job_id": p.job_id,
            "record_a_id": p.record_a_id,
            "record_b_id": p.record_b_id,
            "probability": p.probability,
            "decision": p.decision,
            "features": p.features,
            "record_a_data": _row_to_clean_dict(df_a, str(p.record_a_id)),
            "record_b_data": _row_to_clean_dict(df_b, str(p.record_b_id)),
        })
    return enriched


@router.post("", response_model=JobResponse)
def create_job(
    job_in: JobCreate,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
):
    ds_a = db.query(Dataset).filter(Dataset.id == job_in.dataset_a_id).first()
    ds_b = db.query(Dataset).filter(Dataset.id == job_in.dataset_b_id).first()
    if not ds_a or not ds_b:
        raise HTTPException(status_code=400, detail="Invalid dataset IDs")

    job_id = str(uuid.uuid4())
    job = Job(
        id=job_id,
        dataset_a_id=job_in.dataset_a_id,
        dataset_b_id=job_in.dataset_b_id,
        mapping_config=job_in.mapping_config,
        model_id=job_in.model_id,
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(run_job_background, job_id)
    return job


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Annotated[Session, Depends(get_db)]):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/{job_id}/results", response_model=list[MatchPairResponse])
def get_job_results(
    job_id: str,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    decision: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=1000)] = 50,
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    query = db.query(MatchPair).filter(MatchPair.job_id == job_id)
    if decision:
        query = query.filter(MatchPair.decision == decision)

    total = query.count()
    response.headers["X-Total-Count"] = str(total)
    pairs = (
        query.order_by(MatchPair.probability.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return _enrich_pairs(pairs, job, db)


@router.get("/{job_id}/review-queue", response_model=list[MatchPairResponse])
def get_review_queue(
    job_id: str,
    db: Annotated[Session, Depends(get_db)],
    limit: int = 50,
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    pairs = (
        db.query(MatchPair)
        .outerjoin(ReviewLabel, MatchPair.id == ReviewLabel.pair_id)
        .filter(MatchPair.job_id == job_id)
        .filter(MatchPair.decision == "REVIEW")
        .filter(ReviewLabel.id.is_(None))
        .order_by(MatchPair.probability.desc())
        .limit(limit)
        .all()
    )
    return _enrich_pairs(pairs, job, db)


@router.post("/{job_id}/reviews")
def submit_review(
    job_id: str,
    pair_id: str,
    review_in: ReviewCreate,
    db: Annotated[Session, Depends(get_db)],
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    pair = db.query(MatchPair).filter(MatchPair.id == pair_id, MatchPair.job_id == job_id).first()
    if not pair:
        raise HTTPException(status_code=404, detail="Pair not found")

    label = ReviewLabel(
        id=str(uuid.uuid4()),
        pair_id=pair_id,
        label=review_in.label,
    )
    db.add(label)

    pair.decision = review_in.label
    db.flush()

    all_pairs = db.query(MatchPair).filter(MatchPair.job_id == job_id).all()
    stats = dict(job.stats or {})
    stats["auto_matches"] = sum(1 for p in all_pairs if p.decision == "MATCH")
    stats["reviews_needed"] = sum(1 for p in all_pairs if p.decision == "REVIEW")
    stats["non_matches"] = sum(1 for p in all_pairs if p.decision == "NON_MATCH")
    stats["total_candidates"] = len(all_pairs)
    job.stats = stats

    db.commit()
    return {"status": "success", "label_id": label.id}


@router.get("/{job_id}/analytics", response_model=JobAnalyticsResponse)
def get_job_analytics(job_id: str, db: Annotated[Session, Depends(get_db)]):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    pairs = db.query(MatchPair).filter(MatchPair.job_id == job_id).all()
    reviewed_count = (
        db.query(ReviewLabel)
        .join(MatchPair, ReviewLabel.pair_id == MatchPair.id)
        .filter(MatchPair.job_id == job_id)
        .count()
    )

    probs = [float(p.probability) for p in pairs if p.probability is not None]
    stats = job.stats or {}

    return JobAnalyticsResponse(
        job_id=job_id,
        total_candidates=len(pairs),
        auto_matches=sum(1 for p in pairs if p.decision == "MATCH"),
        reviews_needed=sum(1 for p in pairs if p.decision == "REVIEW"),
        non_matches=sum(1 for p in pairs if p.decision == "NON_MATCH"),
        reviewed_count=reviewed_count,
        processing_time_s=stats.get("processing_time_s"),
        mean_confidence=round(float(np.mean(probs)), 4) if probs else 0.0,
        confidence_histogram=_compute_confidence_histogram(probs),
    )


@router.get("/{job_id}/export")
def export_job_results(
    job_id: str,
    db: Annotated[Session, Depends(get_db)],
    type: str = "all",
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    query = db.query(MatchPair).filter(MatchPair.job_id == job_id)
    if type == "matches":
        query = query.filter(MatchPair.decision == "MATCH")
    elif type == "review":
        query = query.filter(MatchPair.decision == "REVIEW")
    elif type == "non_matches":
        query = query.filter(MatchPair.decision == "NON_MATCH")

    pairs = query.all()
    if not pairs:
        return StreamingResponse(
            iter(["id_A,id_B,decision,probability,confidence\n"]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=job_{job_id}_export.csv"},
        )

    pairs_data = []
    for p in pairs:
        prob = float(p.probability) if p.probability is not None else 0.0
        row_dict = {
            "id_A": str(p.record_a_id),
            "id_B": str(p.record_b_id),
            "decision": str(p.decision),
            "probability": round(prob, 4),
            "confidence": f"{round(prob * 100, 1)}%",
        }
        pairs_data.append((row_dict, p.features))

    df_pairs = pd.DataFrame([item[0] for item in pairs_data])

    dataset_a = db.query(Dataset).filter(Dataset.id == job.dataset_a_id).first()
    dataset_b = db.query(Dataset).filter(Dataset.id == job.dataset_b_id).first()

    df_a = load_dataset_df(dataset_a)
    df_b = load_dataset_df(dataset_b)

    df_export = df_pairs

    if df_a is not None:
        df_export = df_export.merge(df_a.add_prefix("A_"), left_on="id_A", right_index=True, how="left")
    if df_b is not None:
        df_export = df_export.merge(df_b.add_prefix("B_"), left_on="id_B", right_index=True, how="left")

    if df_a is None and df_b is None:
        features_list = [feat if isinstance(feat, dict) else {} for _, feat in pairs_data]
        if features_list and any(features_list):
            df_feat = pd.DataFrame(features_list)
            df_export = pd.concat([df_export, df_feat], axis=1)

    output = io.StringIO()
    df_export.to_csv(output, index=False)
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=job_{job_id}_export.csv"},
    )


