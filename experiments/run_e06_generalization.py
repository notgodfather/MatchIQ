"""
Experiment E6: Cross-Dataset Generalization.
Trains on Febrl4 (Australian records) and tests on Synthetic-India (Hard Mode),
and vice versa, over shared canonical fields (name, address, city).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, precision_score

from matchiq.blocking.rules import block_name_key, block_tfidf_knn, block_token, combine_blocks
from matchiq.features.builder import build_features
from matchiq.features.training import apply_field_dropout
from matchiq.io.loader import load_csv
from matchiq.mapping import apply_mapping
from matchiq.models.train import train_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data" / "raw"
RESULTS_DIR = PROJECT_ROOT / "experiments" / "results"


def _load_shared_features(dataset_name: str):
    if dataset_name == "febrl4":
        df_a = load_csv(DATA_DIR / "febrl4_A.csv").set_index("rec_id")
        df_b = load_csv(DATA_DIR / "febrl4_B.csv").set_index("rec_id")
        links = pd.read_csv(DATA_DIR / "febrl4_true_links.csv")
        mapping = {
            "name":    {"a": ["given_name", "surname"], "b": ["given_name", "surname"]},
            "address": {"a": ["address_1", "address_2"], "b": ["address_1", "address_2"]},
            "city":    {"a": ["suburb"], "b": ["suburb"]},
        }
    else:
        syn_dir = PROJECT_ROOT / "data" / "synthetic" / "india"
        df_a = load_csv(syn_dir / "A.csv").set_index("rec_id")
        df_b = load_csv(syn_dir / "B.csv").set_index("rec_id")
        links = pd.read_csv(syn_dir / "truth.csv")
        mapping = {
            "name":    {"a": ["name"], "b": ["name"]},
            "address": {"a": ["address"], "b": ["address"]},
            "city":    {"a": ["city"], "b": ["city"]},
        }

    true_pairs = set(zip(links["id_A"], links["id_B"]))
    df_a_m = apply_mapping(df_a, mapping, side="a")
    df_b_m = apply_mapping(df_b, mapping, side="b")

    candidates = combine_blocks(
        block_name_key(df_a_m, df_b_m, "_norm_name", "_norm_city"),
        block_token(df_a_m, df_b_m, ["_norm_name", "_norm_address"], max_block_size=1000),
        block_tfidf_knn(df_a_m, df_b_m, ["_norm_name", "_norm_address", "_norm_city"], k=30),
    )

    feats = build_features(df_a_m, df_b_m, candidates)
    feats["label"] = [1 if p in true_pairs else 0 for p in feats.index]
    return feats, true_pairs


def main():
    print("Running E6: Cross-Dataset Generalization...")
    febrl_feats, febrl_truth = _load_shared_features("febrl4")
    india_feats, india_truth = _load_shared_features("synthetic-india")

    results = []
    transfers = [
        ("febrl4", febrl_feats, "synthetic-india-shared", india_feats, india_truth),
        ("synthetic-india-shared", india_feats, "febrl4", febrl_feats, febrl_truth),
    ]

    for train_name, train_df, test_name, test_df, test_truth in transfers:
        train_drop = apply_field_dropout(train_df, dropout_rate=0.2, seed=42)
        X_test = test_df.drop(columns=["label"])
        y_test = test_df["label"].to_numpy()

        for model_type in ["lr", "rf", "lgbm"]:
            model = train_model(train_drop, model_type=model_type)
            y_prob = model.predict_proba(X_test)[:, 1]
            y_pred = (y_prob >= 0.5).astype(int)

            p = precision_score(y_test, y_pred, zero_division=0)
            tp = int(((y_test == 1) & (y_pred == 1)).sum())
            r = tp / len(test_truth) if test_truth else 0.0
            f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
            pr_auc = average_precision_score(y_test, y_prob)

            results.append({
                "train_dataset": train_name,
                "test_dataset": test_name,
                "model": model_type,
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "f1": round(float(f1), 4),
                "pr_auc": round(float(pr_auc), 4),
            })

    df_res = pd.DataFrame(results)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / "e06_generalization.csv"
    df_res.to_csv(out_path, index=False)
    print("\nE6 Cross-Dataset Generalization Results:")
    print(df_res.to_string(index=False))
    print(f"Saved to {out_path}")


if __name__ == "__main__":
    main()
