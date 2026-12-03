"""
Experiment E5: Calibration and Threshold Selection.
Train calibrated LightGBM on combined entity-level splits of Synthetic-India
(with field dropout) and Febrl4, tune thresholds on validation only,
and evaluate once on held-out test splits.
"""
from __future__ import annotations

import json
import pickle
import shutil
import subprocess
from pathlib import Path

import lightgbm
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import f1_score, precision_score, recall_score

from matchiq.blocking.rules import (
    block_exact,
    block_name_key,
    block_tfidf_knn,
    block_token,
    combine_blocks,
)
from matchiq.features.builder import build_features
from matchiq.features.training import apply_field_dropout
from matchiq.io.loader import load_csv
from matchiq.mapping import apply_mapping
from matchiq.models.calibration import (
    compute_calibration_curve,
    compute_calibration_metrics,
    select_thresholds,
    sweep_review_tradeoff,
)
from matchiq.models.train import train_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "raw"
RESULTS_DIR = PROJECT_ROOT / "experiments" / "results"
CORE_MODEL_DIR = PROJECT_ROOT / "core" / "matchiq" / "models"


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_ROOT,
            text=True,
        ).strip()
    except Exception:
        return "unknown"


def _prepare_dataset_splits(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    true_pairs: set[tuple[str, str]],
    mapping: dict,
    include_contact_blockers: bool,
    seed: int,
):
    df_a_m = apply_mapping(df_a, mapping, side="a")
    df_b_m = apply_mapping(df_b, mapping, side="b")

    blocks = []
    if include_contact_blockers:
        blocks.append(block_exact(df_a_m, df_b_m, "_norm_phone"))
        blocks.append(block_exact(df_a_m, df_b_m, "_norm_email"))
    blocks.extend([
        block_name_key(df_a_m, df_b_m, "_norm_name", "_norm_city"),
        block_token(df_a_m, df_b_m, ["_norm_name", "_norm_address"], max_block_size=1000),
        block_tfidf_knn(df_a_m, df_b_m, ["_norm_name", "_norm_address", "_norm_city"], k=50),
    ])
    candidates = combine_blocks(*blocks)

    rng = np.random.default_rng(seed)
    a_ids = df_a_m.index.to_list()
    rng.shuffle(a_ids)
    train_end = int(len(a_ids) * 0.60)
    val_end = int(len(a_ids) * 0.80)

    train_a = set(a_ids[:train_end])
    val_a = set(a_ids[train_end:val_end])
    test_a = set(a_ids[val_end:])

    def _build_split(id_set: set[str]) -> pd.DataFrame:
        pairs = {p for p in candidates if p[0] in id_set}
        feats = build_features(df_a_m, df_b_m, pairs)
        feats["label"] = [1 if p in true_pairs else 0 for p in feats.index]
        return feats

    return _build_split(train_a), _build_split(val_a), _build_split(test_a)


def _eval_split(model, df_split: pd.DataFrame, feature_cols: list[str], lower_t: float, upper_t: float) -> dict:
    X = df_split[feature_cols].astype(float)
    y = df_split["label"].to_numpy()
    prob = model.predict_proba(X)[:, 1]

    auto_mask = prob >= upper_t
    review_mask = (prob >= lower_t) & (prob < upper_t)
    missed_true = int(((prob < lower_t) & (y == 1)).sum())

    y_auto = auto_mask.astype(int)
    cal = compute_calibration_metrics(y, prob)
    return {
        "precision_at_t_match": round(float(precision_score(y, y_auto, zero_division=0)), 4),
        "recall_at_t_match": round(float(recall_score(y, y_auto, zero_division=0)), 4),
        "f1_at_t_match": round(float(f1_score(y, y_auto, zero_division=0)), 4),
        "auto_matches": int(auto_mask.sum()),
        "review_count": int(review_mask.sum()),
        "missed_true_below_t_review": missed_true,
        **cal,
    }


def main():
    print("Running E5: Combined Calibration & Threshold Selection (Synthetic-India + Febrl4)...")
    seed = 42

    # 1. Synthetic-India
    syn_dir = PROJECT_ROOT / "data" / "synthetic" / "india"
    india_a = load_csv(syn_dir / "A.csv").set_index("rec_id")
    india_b = load_csv(syn_dir / "B.csv").set_index("rec_id")
    india_links = pd.read_csv(syn_dir / "truth.csv")
    india_truth = set(zip(india_links["id_A"], india_links["id_B"]))
    india_mapping = {
        "name":     {"a": ["name"],     "b": ["name"]},
        "phone":    {"a": ["phone"],    "b": ["phone"]},
        "email":    {"a": ["email"],    "b": ["email"]},
        "address":  {"a": ["address"],  "b": ["address"]},
        "city":     {"a": ["city"],     "b": ["city"]},
        "postcode": {"a": ["postcode"], "b": ["postcode"]},
    }
    india_tr, india_va, india_te = _prepare_dataset_splits(
        india_a, india_b, india_truth, india_mapping, include_contact_blockers=True, seed=seed
    )

    # 2. Febrl4
    febrl_a = load_csv(DATA_DIR / "febrl4_A.csv").set_index("rec_id")
    febrl_b = load_csv(DATA_DIR / "febrl4_B.csv").set_index("rec_id")
    febrl_links = pd.read_csv(DATA_DIR / "febrl4_true_links.csv")
    febrl_truth = set(zip(febrl_links["id_A"], febrl_links["id_B"]))
    febrl_mapping = {
        "name":     {"a": ["given_name", "surname"], "b": ["given_name", "surname"]},
        "address":  {"a": ["address_1", "address_2"], "b": ["address_1", "address_2"]},
        "city":     {"a": ["suburb"], "b": ["suburb"]},
        "postcode": {"a": ["postcode"], "b": ["postcode"]},
    }
    febrl_tr, febrl_va, febrl_te = _prepare_dataset_splits(
        febrl_a, febrl_b, febrl_truth, febrl_mapping, include_contact_blockers=False, seed=seed
    )

    feature_cols = [c for c in india_tr.columns if c != "label"]

    def _align(df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for col in feature_cols:
            if col not in out.columns:
                out[col] = np.nan
        return out[feature_cols + ["label"]]

    india_tr_drop = apply_field_dropout(_align(india_tr), dropout_rate=0.25, seed=seed)
    train_df = pd.concat([india_tr_drop, _align(febrl_tr)], axis=0)
    val_df = pd.concat([_align(india_va), _align(febrl_va)], axis=0)
    test_df = pd.concat([_align(india_te), _align(febrl_te)], axis=0)

    model = train_model(train_df, model_type="lgbm")

    # Tune thresholds strictly on VALIDATION set
    y_val = val_df["label"].to_numpy()
    y_val_prob = model.predict_proba(val_df[feature_cols].astype(float))[:, 1]
    lower_t, upper_t = select_thresholds(
        y_val,
        y_val_prob,
        target_precision_high=0.985,
        target_recall_low=0.99,
        min_upper_thresh=0.80,
        max_lower_thresh=0.45,
    )
    sweep_df = sweep_review_tradeoff(y_val, y_val_prob, lower_t)

    # Touch TEST sets once for final reported metrics
    y_test = test_df["label"].to_numpy()
    y_test_prob = model.predict_proba(test_df[feature_cols].astype(float))[:, 1]
    prob_true, prob_pred = compute_calibration_curve(y_test, y_test_prob, n_bins=10)

    combined_metrics = _eval_split(model, test_df, feature_cols, lower_t, upper_t)
    india_metrics = _eval_split(model, _align(india_te), feature_cols, lower_t, upper_t)
    febrl_metrics = _eval_split(model, _align(febrl_te), feature_cols, lower_t, upper_t)

    print("\nCalibration Curve (Combined Test Set):")
    for pt, pp in zip(prob_true, prob_pred):
        print(f"  Predicted: {pp:.3f} -> True matches: {pt:.3f}")

    print("\nSelected Thresholds (from Validation Set):")
    print(f"  Auto-ACCEPT (MATCH)  : >= {upper_t:.2f}")
    print(f"  REVIEW               : {lower_t:.2f} to {upper_t:.2f}")
    print(f"  Auto-REJECT (NON)    : <  {lower_t:.2f}")
    print(f"\nCombined Test Metrics       : {combined_metrics}")
    print(f"Synthetic-India Test Metrics: {india_metrics}")
    print(f"Febrl4 Test Metrics         : {febrl_metrics}")

    model_card = {
        "model_id": "lgbm_calibrated_v2",
        "model_type": "lgbm_calibrated",
        "training_datasets": ["synthetic-india", "febrl4"],
        "split_seed": seed,
        "git_commit": _git_commit(),
        "library_versions": {
            "lightgbm": lightgbm.__version__,
            "scikit-learn": sklearn.__version__,
            "pandas": pd.__version__,
        },
        "thresholds": {
            "match": upper_t,
            "review": lower_t,
        },
        "metrics": combined_metrics,
        "per_dataset_metrics": {
            "synthetic_india_test": india_metrics,
            "febrl4_test": febrl_metrics,
        },
        "features": feature_cols,
        "calibration_data": {
            "prob_true": prob_true.tolist(),
            "prob_pred": prob_pred.tolist(),
        },
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    sweep_path = RESULTS_DIR / "e05_threshold_sweep.csv"
    sweep_df.to_csv(sweep_path, index=False)
    print(f"\nThreshold sweep saved to {sweep_path}")

    card_path = RESULTS_DIR / "model_card.json"
    with open(card_path, "w") as f:
        json.dump(model_card, f, indent=2)
    print(f"Model card saved to {card_path}")

    model_path = RESULTS_DIR / "model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"Model saved to {model_path}")

    CORE_MODEL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(model_path, CORE_MODEL_DIR / "model.pkl")
    shutil.copy2(card_path, CORE_MODEL_DIR / "model_card.json")
    print(f"Synced model artifacts to {CORE_MODEL_DIR}")


if __name__ == "__main__":
    main()
