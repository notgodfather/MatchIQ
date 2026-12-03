"""
End-to-end pipeline execution (T4.6).
"""
from __future__ import annotations

import json
import logging
import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from matchiq.blocking.rules import (
    block_exact,
    block_name_key,
    block_tfidf_knn,
    block_token,
    combine_blocks,
)
from matchiq.features.builder import build_features
from matchiq.io.loader import load_csv
from matchiq.mapping import apply_mapping
from matchiq.resolution import resolve_one_to_one

logger = logging.getLogger(__name__)
ID_CANDIDATE_COLS = ("rec_id", "id", "ID", "recId", "record_id")


def _set_record_index(df: pd.DataFrame) -> pd.DataFrame:
    """Index DataFrame by a recognized record-ID column, or synthesize row_N IDs."""
    for col in ID_CANDIDATE_COLS:
        if col in df.columns:
            out = df.copy()
            out[col] = out[col].astype(str)
            return out.set_index(col)
    out = df.copy()
    out.index = [f"row_{i}" for i in range(len(out))]
    out.index.name = "rec_id"
    return out


def run_pipeline(
    df_a_path: Path | str,
    df_b_path: Path | str,
    mapping: dict[str, Any],
    model_path: Path | str,
    model_card_path: Path | str,
    output_path: Path | str,
    enable_tfidf: bool = False,
    progress_cb: Callable[[str, float], None] | None = None,
) -> pd.DataFrame:
    """
    Runs the end-to-end matching pipeline.
    1. Loads datasets
    2. Maps columns & normalizes
    3. Blocks candidate pairs
    4. Builds features
    5. Predicts calibrated probabilities
    6. Resolves 1-to-1 matches & assigns 3-way decisions
    7. Saves results CSV
    """
    def _report(stage: str, pct: float) -> None:
        if progress_cb is not None:
            progress_cb(stage, pct)

    _report("initializing", 10.0)
    logger.info("1. Loading data...")
    df_a = _set_record_index(load_csv(df_a_path))
    df_b = _set_record_index(load_csv(df_b_path))

    _report("normalizing", 25.0)
    logger.info("2. Applying mapping...")
    df_a_mapped = apply_mapping(df_a, mapping, side="a")
    df_b_mapped = apply_mapping(df_b, mapping, side="b")

    _report("blocking", 45.0)
    logger.info("3. Generating candidate pairs (Blocking)...")
    blocks = []
    if "_norm_phone" in df_a_mapped.columns and "_norm_phone" in df_b_mapped.columns:
        blocks.append(block_exact(df_a_mapped, df_b_mapped, "_norm_phone"))
    if "_norm_email" in df_a_mapped.columns and "_norm_email" in df_b_mapped.columns:
        blocks.append(block_exact(df_a_mapped, df_b_mapped, "_norm_email"))

    blocks.append(block_name_key(df_a_mapped, df_b_mapped, "_norm_name", "_norm_city"))
    blocks.append(block_token(df_a_mapped, df_b_mapped, ["_norm_name", "_norm_address"], max_block_size=1000))
    if enable_tfidf:
        blocks.append(
            block_tfidf_knn(
                df_a_mapped,
                df_b_mapped,
                ["_norm_name", "_norm_address", "_norm_city"],
                k=10,
            )
        )

    candidate_pairs = combine_blocks(*blocks)
    logger.info("   Generated %d candidate pairs.", len(candidate_pairs))

    _report("features", 65.0)
    logger.info("4. Building features...")
    features_df = build_features(df_a_mapped, df_b_mapped, candidate_pairs)

    with open(model_card_path, "r") as f:
        model_card = json.load(f)
    feature_cols = model_card["features"]

    if features_df.empty:
        logger.info("   No features to predict (0 candidate pairs).")
        out_cols = ["id_A", "id_B", "probability", "decision"] + feature_cols
        empty_df = pd.DataFrame(columns=out_cols)
        empty_df.to_csv(output_path, index=False)
        _report("completed", 100.0)
        return empty_df

    _report("scoring", 80.0)
    logger.info("5. Predicting probabilities...")
    with open(model_path, "rb") as f:
        model = pickle.load(f)

    for col in feature_cols:
        if col not in features_df.columns:
            features_df[col] = np.nan
    X = features_df[feature_cols].astype(float)

    probs = model.predict_proba(X)[:, 1]
    features_df["probability"] = probs

    t_match = float(model_card["thresholds"]["match"])
    t_review = float(model_card["thresholds"]["review"])

    _report("resolution", 90.0)
    logger.info("6. Resolving 1-to-1 matches...")
    features_df = features_df.reset_index()

    resolved_df = resolve_one_to_one(
        features_df,
        id_col_a="id_A",
        id_col_b="id_B",
        prob_col="probability",
        lower_threshold=t_review,
    )

    out_cols = ["id_A", "id_B", "probability", "decision"] + feature_cols
    if resolved_df.empty:
        empty_df = pd.DataFrame(columns=out_cols)
        empty_df.to_csv(output_path, index=False)
        _report("completed", 100.0)
        return empty_df

    resolved_df["decision"] = resolved_df["probability"].apply(
        lambda p: "MATCH" if p >= t_match else "REVIEW"
    )

    logger.info("   Found %d auto-matches.", len(resolved_df[resolved_df["decision"] == "MATCH"]))
    logger.info("   Found %d reviews.", len(resolved_df[resolved_df["decision"] == "REVIEW"]))

    logger.info("7. Saving results to %s...", output_path)
    resolved_df[out_cols].to_csv(output_path, index=False)

    _report("completed", 100.0)
    logger.info("Pipeline complete!")
    return resolved_df[out_cols]
