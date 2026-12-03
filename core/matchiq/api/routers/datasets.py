"""
Dataset endpoints.
"""
import uuid
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from matchiq.api.schemas.dataset import DatasetResponse
from matchiq.api.services.dataset_io import find_dataset_file
from matchiq.db.database import get_db
from matchiq.db.models import Dataset
from matchiq.io.loader import ValidationError, load_csv
from matchiq.io.profiler import profile_dataframe

router = APIRouter(prefix="/datasets", tags=["Datasets"])

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DEMO_PRESETS = {
    "quick_demo": {
        "folder": "01_quick_demo_india",
        "label": "Quick Demo (India · 200 rows)",
    },
    "hard_mode": {
        "folder": "03_synthetic_india_hard_mode",
        "label": "Hard Mode (No Phone/Email · 500 rows)",
    },
    "febrl1": {
        "folder": "05_febrl1_australia",
        "label": "Febrl 1 Benchmark (Australia · 500 rows)",
    },
}


class DemoDatasetPairResponse(BaseModel):
    preset: str
    label: str
    dataset_a: DatasetResponse
    dataset_b: DatasetResponse


def _ingest_csv_bytes(filename: str, content: bytes, db: Session) -> Dataset:
    dataset_id = str(uuid.uuid4())
    file_path = UPLOAD_DIR / f"{dataset_id}_{filename}"
    file_path.write_bytes(content)

    try:
        df = load_csv(file_path)
    except ValidationError as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(e))
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Failed to read CSV: {e}")

    profile = profile_dataframe(df)

    db_dataset = Dataset(
        id=dataset_id,
        filename=filename,
        file_path=str(file_path),
        size_bytes=len(content),
        row_count=len(df),
        profile_data=profile,
    )
    db.add(db_dataset)
    db.commit()
    db.refresh(db_dataset)
    return db_dataset


@router.post("", response_model=DatasetResponse)
def upload_dataset(
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    content = file.file.read()
    return _ingest_csv_bytes(file.filename, content, db)


@router.post("/demo/{preset}", response_model=DemoDatasetPairResponse)
def load_demo_dataset(
    preset: str,
    db: Annotated[Session, Depends(get_db)],
):
    if preset not in DEMO_PRESETS:
        raise HTTPException(status_code=404, detail=f"Unknown demo preset: {preset}")

    meta = DEMO_PRESETS[preset]
    base_rel = f"data/test_datasets/{meta['folder']}"
    path_a = find_dataset_file(f"{base_rel}/A.csv")
    path_b = find_dataset_file(f"{base_rel}/B.csv")
    if not path_a or not path_b:
        raise HTTPException(status_code=404, detail="Demo dataset files not found on disk")

    ds_a = _ingest_csv_bytes(f"{preset}_A.csv", Path(path_a).read_bytes(), db)
    ds_b = _ingest_csv_bytes(f"{preset}_B.csv", Path(path_b).read_bytes(), db)

    return DemoDatasetPairResponse(
        preset=preset,
        label=meta["label"],
        dataset_a=ds_a,
        dataset_b=ds_b,
    )


@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: str,
    db: Annotated[Session, Depends(get_db)],
    n: int = 20,
):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    resolved = find_dataset_file(dataset.file_path)
    if not resolved:
        raise HTTPException(status_code=404, detail="Dataset file not found on disk")

    try:
        df = load_csv(resolved).head(n).astype(object)
        df = df.where(pd.notna(df), None)
        return {"columns": df.columns.tolist(), "rows": df.to_dict(orient="records")}
    except (ValidationError, OSError, ValueError, pd.errors.ParserError) as e:
        raise HTTPException(status_code=500, detail=f"Failed to read preview: {e}")
