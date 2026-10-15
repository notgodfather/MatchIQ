"""
Jobs router for running and querying matching pipelines.
"""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session

from matchiq.db.database import get_db
from matchiq.db.models import Job, Dataset, MatchPair, ReviewLabel
from matchiq.api.schemas.job import JobCreate, JobResponse, MatchPairResponse, ReviewCreate
from matchiq.api.services.runner import run_job_background

router = APIRouter(prefix="/jobs", tags=["Jobs"])

@router.post("", response_model=JobResponse)
def create_job(job_in: JobCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    # Validate datasets exist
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
        model_id=job_in.model_id
    )
    
    db.add(job)
    db.commit()
    db.refresh(job)
    
    # Launch background task
    background_tasks.add_task(run_job_background, job_id)
    
    return job

@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/{job_id}/results", response_model=List[MatchPairResponse])
def get_job_results(
    job_id: str, 
    decision: Optional[str] = None, 
    page: int = Query(1, ge=1), 
    page_size: int = Query(50, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    query = db.query(MatchPair).filter(MatchPair.job_id == job_id)
    if decision:
        query = query.filter(MatchPair.decision == decision)
        
    pairs = query.offset((page - 1) * page_size).limit(page_size).all()
    return pairs

@router.get("/{job_id}/review-queue", response_model=List[MatchPairResponse])
def get_review_queue(job_id: str, limit: int = 10, db: Session = Depends(get_db)):
    # Find REVIEW decisions that don't have a label yet
    query = db.query(MatchPair).outerjoin(ReviewLabel, MatchPair.id == ReviewLabel.pair_id) \
              .filter(MatchPair.job_id == job_id) \
              .filter(MatchPair.decision == "REVIEW") \
              .filter(ReviewLabel.id == None) \
              .limit(limit)
    return query.all()

@router.post("/{job_id}/reviews")
def submit_review(job_id: str, pair_id: str, review_in: ReviewCreate, db: Session = Depends(get_db)):
    pair = db.query(MatchPair).filter(MatchPair.id == pair_id, MatchPair.job_id == job_id).first()
    if not pair:
        raise HTTPException(status_code=404, detail="Pair not found")
        
    label = ReviewLabel(
        id=str(uuid.uuid4()),
        pair_id=pair_id,
        label=review_in.label
    )
    db.add(label)
    
    # Update decision directly on the pair so export and queries reflect human review
    pair.decision = review_in.label
    db.commit()
    return {"status": "success", "label_id": label.id}

from fastapi.responses import StreamingResponse
import io
import os
import pandas as pd
from typing import Optional


def _find_file(raw_path: str) -> Optional[str]:
    """Robustly resolve dataset file path across local dev and containerized setups."""
    if not raw_path:
        return None
    if os.path.isabs(raw_path) and os.path.exists(raw_path):
        return raw_path

    curr_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        raw_path,
        os.path.join(os.getcwd(), raw_path),
        os.path.join(os.getcwd(), "core", raw_path),
        os.path.abspath(os.path.join(curr_dir, "..", "..", "..", raw_path)),
        os.path.abspath(os.path.join(curr_dir, "..", "..", "..", "..", raw_path)),
        os.path.abspath(os.path.join(curr_dir, "..", "..", "..", "..", "core", raw_path)),
        os.path.abspath(os.path.join("/app", raw_path)),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def _load_dataset_df(dataset: Optional[Dataset]) -> Optional[pd.DataFrame]:
    """Loads dataset into DataFrame with string index corresponding to record IDs."""
    if not dataset or not dataset.file_path:
        return None
    path = _find_file(dataset.file_path)
    if not path:
        return None

    try:
        df = pd.read_csv(path, dtype=str)
    except UnicodeDecodeError:
        try:
            df = pd.read_csv(path, dtype=str, encoding="latin-1")
        except Exception:
            return None
    except Exception:
        return None

    if df.empty:
        return None

    # Identify record ID column
    for col in ["rec_id", "id", "ID", "recId", "record_id"]:
        if col in df.columns:
            df = df.set_index(col)
            break

    df.index = df.index.astype(str)
    return df


@router.get("/{job_id}/export")
def export_job_results(job_id: str, type: str = "all", db: Session = Depends(get_db)):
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
            headers={"Content-Disposition": f"attachment; filename=job_{job_id}_export.csv"}
        )

    # Base pairs metadata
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

    # Attempt to load original datasets for full descriptive attributes
    dataset_a = db.query(Dataset).filter(Dataset.id == job.dataset_a_id).first()
    dataset_b = db.query(Dataset).filter(Dataset.id == job.dataset_b_id).first()

    df_a = _load_dataset_df(dataset_a)
    df_b = _load_dataset_df(dataset_b)

    df_export = df_pairs

    if df_a is not None:
        df_export = df_export.merge(df_a.add_prefix("A_"), left_on="id_A", right_index=True, how="left")
    if df_b is not None:
        df_export = df_export.merge(df_b.add_prefix("B_"), left_on="id_B", right_index=True, how="left")

    # If raw dataset files were missing (e.g. wiped storage), unpack features as fallback
    if df_a is None and df_b is None:
        features_list = []
        for _, feat in pairs_data:
            features_list.append(feat if isinstance(feat, dict) else {})
        if features_list and any(features_list):
            df_feat = pd.DataFrame(features_list)
            df_export = pd.concat([df_export, df_feat], axis=1)

    output = io.StringIO()
    df_export.to_csv(output, index=False)
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=job_{job_id}_export.csv"}
    )


