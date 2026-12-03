"""
Background job runner using the core pipeline.
"""
from __future__ import annotations

import datetime
import os
import time
import traceback
import uuid

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from matchiq.api.services.dataset_io import find_dataset_file
from matchiq.db.database import SessionLocal
from matchiq.db.models import Dataset, Job, JobStatus, MatchPair
from matchiq.pipeline import run_pipeline


def _compute_confidence_histogram(probs: list[float], bins: int = 10) -> list[dict]:
    """Compute a 10-bin histogram over [0.0, 1.0] for dashboard charts."""
    if not probs:
        return [
            {"bin": f"{i * 10}-{(i + 1) * 10}%", "min": i / bins, "max": (i + 1) / bins, "count": 0}
            for i in range(bins)
        ]
    counts, edges = np.histogram(probs, bins=bins, range=(0.0, 1.0))
    return [
        {
            "bin": f"{round(edges[i] * 100)}-{round(edges[i + 1] * 100)}%",
            "min": round(float(edges[i]), 2),
            "max": round(float(edges[i + 1]), 2),
            "count": int(counts[i]),
        }
        for i in range(bins)
    ]


def run_job_background(job_id: str) -> None:
    """Run the matching pipeline in the background and persist results/stats."""
    db: Session = SessionLocal()
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        db.close()
        return

    t_start = time.perf_counter()
    try:
        job.status = JobStatus.RUNNING
        job.stage = "initializing"
        job.progress = 5.0
        db.commit()

        dataset_a = db.query(Dataset).filter(Dataset.id == job.dataset_a_id).first()
        dataset_b = db.query(Dataset).filter(Dataset.id == job.dataset_b_id).first()

        path_a = find_dataset_file(dataset_a.file_path if dataset_a else None)
        path_b = find_dataset_file(dataset_b.file_path if dataset_b else None)
        if not path_a or not path_b:
            raise FileNotFoundError("Uploaded dataset files could not be found on disk.")

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        model_path = os.path.join(base_dir, "models", "model.pkl")
        model_card_path = os.path.join(base_dir, "models", "model_card.json")

        output_dir = os.path.join(os.path.dirname(base_dir), "data", "uploads")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, f"job_{job_id}_results.csv")

        def update_progress(stage: str, pct: float) -> None:
            job.stage = stage
            job.progress = float(pct)
            db.commit()

        enable_tfidf = os.getenv("MATCHIQ_ENABLE_TFIDF", "false").lower() == "true"

        resolved_df = run_pipeline(
            df_a_path=path_a,
            df_b_path=path_b,
            mapping=job.mapping_config,
            model_path=model_path,
            model_card_path=model_card_path,
            output_path=output_path,
            enable_tfidf=enable_tfidf,
            progress_cb=update_progress,
        )

        job.stage = "saving"
        job.progress = 95.0
        db.commit()

        match_objects = []
        for row in resolved_df.itertuples(index=False):
            row_dict = row._asdict()
            features = {
                k: (None if pd.isna(v) else float(v) if isinstance(v, (int, float, np.number)) else v)
                for k, v in row_dict.items()
                if k not in ("id_A", "id_B", "probability", "decision")
            }

            mp = MatchPair(
                id=str(uuid.uuid4()),
                job_id=job.id,
                record_a_id=str(row.id_A),
                record_b_id=str(row.id_B),
                probability=float(row.probability),
                decision=str(row.decision),
                features=features,
            )
            match_objects.append(mp)

        if match_objects:
            db.bulk_save_objects(match_objects)

        probs = [float(p) for p in resolved_df["probability"].tolist()] if not resolved_df.empty else []
        matches_count = int((resolved_df["decision"] == "MATCH").sum()) if not resolved_df.empty else 0
        reviews_count = int((resolved_df["decision"] == "REVIEW").sum()) if not resolved_df.empty else 0
        elapsed_s = round(time.perf_counter() - t_start, 3)

        job.stats = {
            "auto_matches": matches_count,
            "reviews_needed": reviews_count,
            "non_matches": 0,
            "total_candidates": len(resolved_df),
            "processing_time_s": elapsed_s,
            "mean_confidence": round(float(np.mean(probs)), 4) if probs else 0.0,
            "confidence_histogram": _compute_confidence_histogram(probs),
        }

        job.status = JobStatus.COMPLETED
        job.stage = "completed"
        job.progress = 100.0
        job.completed_at = datetime.datetime.now(datetime.UTC)

        db.commit()

    except Exception as e:  # noqa: BLE001 - top-level background task must persist failure state
        job.status = JobStatus.FAILED
        job.stage = "failed"
        job.error = str(e) + "\n" + traceback.format_exc()
        db.commit()
    finally:
        db.close()
