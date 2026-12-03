"""
Experiment E1: Does ML beat baselines?
Compares B1, B2, LR, RF, LGBM, XGB using 5-fold entity-level cross-validation
on Febrl4 and Synthetic-India (standard + hard mode), reporting mean ± std and PR-AUC.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import KFold

from matchiq.baselines import baseline_b1, baseline_b2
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
DATA_DIR = PROJECT_ROOT / "data" / "raw"
RESULTS_DIR = PROJECT_ROOT / "experiments" / "results"


def evaluate_models(dataset_name: str, hard_mode: bool = False, n_folds: int = 5):
    print(f"\n{'='*50}\nEvaluating E1 ({n_folds}-fold CV) on {dataset_name} (hard_mode={hard_mode})\n{'='*50}")

    if dataset_name == "febrl4":
        df_a = load_csv(DATA_DIR / "febrl4_A.csv").set_index("rec_id")
        df_b = load_csv(DATA_DIR / "febrl4_B.csv").set_index("rec_id")
        true_links_df = pd.read_csv(DATA_DIR / "febrl4_true_links.csv")
        mapping = {
            "name":    {"a": ["given_name", "surname"], "b": ["given_name", "surname"]},
            "address": {"a": ["address_1", "address_2"], "b": ["address_1", "address_2"]},
            "city":    {"a": ["suburb"],  "b": ["suburb"]},
            "postcode":{"a": ["postcode"],"b": ["postcode"]},
            "dob":     {"a": ["date_of_birth"], "b": ["date_of_birth"]},
        }
    elif dataset_name == "synthetic-india":
        syn_dir = PROJECT_ROOT / "data" / "synthetic" / "india"
        df_a = load_csv(syn_dir / "A.csv").set_index("rec_id")
        df_b = load_csv(syn_dir / "B.csv").set_index("rec_id")
        true_links_df = pd.read_csv(syn_dir / "truth.csv")
        mapping = {
            "name":     {"a": ["name"],     "b": ["name"]},
            "address":  {"a": ["address"],  "b": ["address"]},
            "city":     {"a": ["city"],     "b": ["city"]},
            "postcode": {"a": ["postcode"], "b": ["postcode"]},
        }
        if not hard_mode:
            mapping["phone"] = {"a": ["phone"], "b": ["phone"]}
            mapping["email"] = {"a": ["email"], "b": ["email"]}
    else:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    true_pairs = set(zip(true_links_df["id_A"], true_links_df["id_B"]))

    df_a_mapped = apply_mapping(df_a, mapping, side="a")
    df_b_mapped = apply_mapping(df_b, mapping, side="b")

    blocks = []
    if not hard_mode and dataset_name != "febrl4":
        blocks.append(block_exact(df_a_mapped, df_b_mapped, "_norm_phone"))
        blocks.append(block_exact(df_a_mapped, df_b_mapped, "_norm_email"))

    blocks.append(block_name_key(df_a_mapped, df_b_mapped, "_norm_name", "_norm_city"))
    blocks.append(block_token(df_a_mapped, df_b_mapped, ["_norm_name", "_norm_address"], max_block_size=1000))
    blocks.append(block_tfidf_knn(df_a_mapped, df_b_mapped, ["_norm_name", "_norm_address", "_norm_city"], k=50))

    candidate_pairs = combine_blocks(*blocks)
    print(f"Total candidate pairs: {len(candidate_pairs)}")

    # Precompute full feature matrix once, then slice by entity-level CV folds
    all_features = build_features(df_a_mapped, df_b_mapped, candidate_pairs)
    all_features["label"] = [1 if p in true_pairs else 0 for p in all_features.index]

    a_ids = np.array(df_a_mapped.index.to_list())
    kf = KFold(n_splits=n_folds, shuffle=True, random_state=42)

    fold_records = []
    idx_a_series = all_features.index.get_level_values("id_A")

    for fold_idx, (train_idx, test_idx) in enumerate(kf.split(a_ids)):
        train_a = set(a_ids[train_idx])
        test_a = set(a_ids[test_idx])

        train_df = all_features[idx_a_series.isin(train_a)].copy()
        test_df = all_features[idx_a_series.isin(test_a)].copy()

        train_df = apply_field_dropout(train_df, dropout_rate=0.2, seed=42 + fold_idx)
        X_test = test_df.drop(columns=["label"])
        y_test_true = test_df["label"].to_numpy()
        test_true_pairs = {p for p in true_pairs if p[0] in test_a}

        for model_type in ["lr", "rf", "lgbm", "xgb"]:
            t0 = time.time()
            model = train_model(train_df, model_type=model_type)
            t_train = time.time() - t0

            t0 = time.time()
            y_prob = model.predict_proba(X_test)[:, 1]
            y_pred = (y_prob >= 0.5).astype(int)
            t_pred = time.time() - t0

            p = precision_score(y_test_true, y_pred, zero_division=0)
            tp_count = int(((y_test_true == 1) & (y_pred == 1)).sum())
            r = tp_count / len(test_true_pairs) if len(test_true_pairs) > 0 else 0.0
            f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
            pr_auc = average_precision_score(y_test_true, y_prob) if y_test_true.sum() > 0 else 0.0
            roc_auc = roc_auc_score(y_test_true, y_prob) if len(np.unique(y_test_true)) > 1 else 0.0

            fold_records.append({
                "model": model_type,
                "fold": fold_idx,
                "precision": p,
                "recall": r,
                "f1": f1,
                "pr_auc": pr_auc,
                "roc_auc": roc_auc,
                "train_time_s": t_train,
                "pred_time_s": t_pred,
            })

        # Evaluate baselines on fold 0 test entity set (or each fold)
        test_b_ids = list({p[1] for p in test_df.index})
        df_a_test = df_a_mapped.loc[list(test_a)]
        df_b_test = df_b_mapped.loc[test_b_ids]
        for fn, label in [(baseline_b1, "B1"), (baseline_b2, "B2")]:
            res_b = fn(df_a_test, df_b_test, test_true_pairs)
            fold_records.append({
                "model": label,
                "fold": fold_idx,
                "precision": res_b["precision"],
                "recall": res_b["recall"],
                "f1": res_b["f1"],
                "pr_auc": np.nan,
                "roc_auc": np.nan,
                "train_time_s": 0.0,
                "pred_time_s": res_b["runtime_s"],
            })

    fold_df = pd.DataFrame(fold_records)
    summary = (
        fold_df.groupby("model", sort=False)
        .agg(
            precision=("precision", "mean"),
            precision_std=("precision", "std"),
            recall=("recall", "mean"),
            recall_std=("recall", "std"),
            f1=("f1", "mean"),
            f1_std=("f1", "std"),
            pr_auc=("pr_auc", "mean"),
            roc_auc=("roc_auc", "mean"),
            train_time_s=("train_time_s", "mean"),
            pred_time_s=("pred_time_s", "mean"),
        )
        .reset_index()
    )

    print("\n5-Fold CV Results (mean ± std):")
    print(summary.round(4).to_string(index=False))

    suffix = "_hard" if hard_mode else ""
    out_file = RESULTS_DIR / f"e01_ml_baselines_{dataset_name.replace('-', '_')}{suffix}.csv"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(out_file, index=False)
    print(f"\nSaved to {out_file}\n")


def main():
    evaluate_models("febrl4")
    evaluate_models("synthetic-india")
    evaluate_models("synthetic-india", hard_mode=True)


if __name__ == "__main__":
    main()
