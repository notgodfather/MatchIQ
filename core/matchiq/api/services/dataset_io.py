"""
Shared dataset file resolution and loading helpers for API services and routers.
"""
from __future__ import annotations

import os

import pandas as pd

from matchiq.db.models import Dataset
from matchiq.pipeline import ID_CANDIDATE_COLS


def find_dataset_file(raw_path: str | None) -> str | None:
    """Resolve dataset file path across local dev and containerized setups."""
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
    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate
    return None


def load_dataset_df(dataset: Dataset | None) -> pd.DataFrame | None:
    """Load dataset into a DataFrame indexed by record ID string."""
    if not dataset or not dataset.file_path:
        return None
    path = find_dataset_file(dataset.file_path)
    if not path:
        return None

    try:
        df = pd.read_csv(path, dtype=str)
    except UnicodeDecodeError:
        try:
            df = pd.read_csv(path, dtype=str, encoding="latin-1")
        except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):
            return None
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return None

    if df.empty:
        return None

    indexed = False
    for col in ID_CANDIDATE_COLS:
        if col in df.columns:
            df[col] = df[col].astype(str)
            df = df.set_index(col)
            indexed = True
            break

    if not indexed:
        df.index = [f"row_{i}" for i in range(len(df))]

    df.index = df.index.astype(str)
    return df
