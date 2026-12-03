"""
Experiment E3: Feature Importance and Drop-Field Ablations.
Evaluates permutation importance on LightGBM and measures performance when
phone, email, or both (hard mode) are removed at test time.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score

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
from matchiq.models.train import train_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "experiments" / "results"


def _mask_fields(df: pd.DataFrame, fields: list[str]) -> pd.DataFrame:
    out = df.copy()
    for field in fields:
        cols = [c for c in out.columns if c.startswith(f"{field}_")]
        missing_col = f"{field}_missing"
        for c in cols:
            if c == missing_col:
                out[c] = 1
            else:
                out[c] = np.nan
    return out


def main():
    print("Running E3: Permutation Importance & Drop-Field Ablations...")
    syn_dir = PROJECT_ROOT / "data" / "synthetic" / "india"
    df_a = load_csv(syn_dir / "A.csv").set_index("rec_id")
    df_b = load_csv(syn_dir / "B.csv").set_index("rec_id")
    true_links_df = pd.read_csv(syn_dir / "truth.csv")
    mapping = {
        "name":     {"a": ["name"],     "b": ["name"]},
        "phone":    {"a": ["phone"],    "b": ["phone"]},
        "email":    {"a": ["email"],    "b": ["email"]},
        "address":  {"a": ["address"],  "b": ["address"]},
        "city":     {"a": ["city"],     "b": ["city"]},
        "postcode": {"a": ["postcode"], "b": ["postcode"]},
    }
    true_pairs = set(zip(true_links_df["id_A"], true_links_df["id_B"]))

    df_a_mapped = apply_mapping(df_a, mapping, side="a")
    df_b_mapped = apply_mapping(df_b, mapping, side="b")

    candidate_pairs = combine_blocks(
        block_exact(df_a_mapped, df_b_mapped, "_norm_phone"),
        block_exact(df_a_mapped, df_b_mapped, "_norm_email"),
        block_name_key(df_a_mapped, df_b_mapped, "_norm_name", "_norm_city"),
        block_token(df_a_mapped, df_b_mapped, ["_norm_name", "_norm_address"], max_block_size=1000),
        block_tfidf_knn(df_a_mapped, df_b_mapped, ["_norm_name", "_norm_address", "_norm_city"], k=50),
    )

    rng = np.random.default_rng(42)
    a_ids = df_a_mapped.index.to_list()
    rng.shuffle(a_ids)
    split_idx = int(len(a_ids) * 0.6)
    train_a, test_a = set(a_ids[:split_idx]), set(a_ids[split_idx:])

    train_feats = build_features(df_a_mapped, df_b_mapped, {p for p in candidate_pairs if p[0] in train_a})
    train_feats["label"] = [1 if p in true_pairs else 0 for p in train_feats.index]
    train_feats_dropout = apply_field_dropout(train_feats, dropout_rate=0.2, seed=42)

    test_feats = build_features(df_a_mapped, df_b_mapped, {p for p in candidate_pairs if p[0] in test_a})
    y_test = np.array([1 if p in true_pairs else 0 for p in test_feats.index])

    model_with_dropout = train_model(train_feats_dropout, model_type="lgbm")
    model_no_dropout = train_model(train_feats, model_type="lgbm")

    # 1. Permutation importance on full test set
    perm = permutation_importance(
        model_with_dropout,
        test_feats,
        y_test,
        scoring="average_precision",
        n_repeats=5,
        random_state=42,
        n_jobs=1,
    )
    imp_df = pd.DataFrame({
        "feature": list(test_feats.columns),
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False)

    # 2. Drop-field ablation comparing model trained WITH vs WITHOUT field dropout
    scenarios = [
        ("full", []),
        ("drop_phone", ["phone"]),
        ("drop_email", ["email"]),
        ("hard_mode_no_phone_email", ["phone", "email"]),
        ("name_address_only", ["phone", "email", "city", "postcode"]),
    ]

    ablation_rows = []
    for train_regime, model in [("with_field_dropout", model_with_dropout), ("no_field_dropout", model_no_dropout)]:
        for scenario_name, drop_fields in scenarios:
            X_eval = _mask_fields(test_feats, drop_fields)
            y_prob = model.predict_proba(X_eval)[:, 1]
            y_pred = (y_prob >= 0.5).astype(int)
            ablation_rows.append({
                "train_regime": train_regime,
                "scenario": scenario_name,
                "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
                "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
                "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
            })

    ablation_df = pd.DataFrame(ablation_rows)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    imp_df.to_csv(RESULTS_DIR / "e03_feature_importance.csv", index=False)
    ablation_df.to_csv(RESULTS_DIR / "e03_ablations.csv", index=False)

    print("\nTop 10 Features by Permutation Importance (PR-AUC drop):")
    print(imp_df.head(10).to_string(index=False))
    print("\nAblation Results:")
    print(ablation_df.to_string(index=False))


if __name__ == "__main__":
    main()
