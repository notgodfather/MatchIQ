"""
Experiment E4: Noise Robustness Sweep (0% to 40% injected noise).
Evaluates B1, B2, LR, RF, and LightGBM across increasing Synthetic-India noise levels.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score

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
from matchiq.synthetic.generator import GeneratorConfig, generate

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "experiments" / "results"


def main():
    print("Running E4: Noise Robustness Sweep (0.0 -> 0.4)...")
    noise_levels = [0.0, 0.1, 0.2, 0.3, 0.4]
    mapping = {
        "name":     {"a": ["name"],     "b": ["name"]},
        "phone":    {"a": ["phone"],    "b": ["phone"]},
        "email":    {"a": ["email"],    "b": ["email"]},
        "address":  {"a": ["address"],  "b": ["address"]},
        "city":     {"a": ["city"],     "b": ["city"]},
        "postcode": {"a": ["postcode"], "b": ["postcode"]},
    }

    rows = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for noise_level in noise_levels:
            out_dir = Path(tmpdir) / f"noise_{noise_level}"
            cfg = GeneratorConfig(n_entities=1500, overlap_frac=0.75, noise_level=noise_level, seed=42)
            generate(cfg, out_dir=out_dir)

            df_a = load_csv(out_dir / "A.csv").set_index("rec_id")
            df_b = load_csv(out_dir / "B.csv").set_index("rec_id")
            truth_df = pd.read_csv(out_dir / "truth.csv")
            true_pairs = set(zip(truth_df["id_A"], truth_df["id_B"]))

            df_a_m = apply_mapping(df_a, mapping, side="a")
            df_b_m = apply_mapping(df_b, mapping, side="b")

            candidates = combine_blocks(
                block_exact(df_a_m, df_b_m, "_norm_phone"),
                block_exact(df_a_m, df_b_m, "_norm_email"),
                block_name_key(df_a_m, df_b_m, "_norm_name", "_norm_city"),
                block_token(df_a_m, df_b_m, ["_norm_name", "_norm_address"], max_block_size=1000),
                block_tfidf_knn(df_a_m, df_b_m, ["_norm_name", "_norm_address", "_norm_city"], k=30),
            )

            rng = np.random.default_rng(42)
            a_ids = df_a_m.index.to_list()
            rng.shuffle(a_ids)
            split_idx = int(len(a_ids) * 0.6)
            train_a, test_a = set(a_ids[:split_idx]), set(a_ids[split_idx:])

            train_feats = build_features(df_a_m, df_b_m, {p for p in candidates if p[0] in train_a})
            train_feats["label"] = [1 if p in true_pairs else 0 for p in train_feats.index]
            train_feats = apply_field_dropout(train_feats, dropout_rate=0.2, seed=42)

            test_feats = build_features(df_a_m, df_b_m, {p for p in candidates if p[0] in test_a})
            y_test = np.array([1 if p in true_pairs else 0 for p in test_feats.index])
            test_true_pairs = {p for p in true_pairs if p[0] in test_a}

            for model_type in ["lr", "rf", "lgbm"]:
                model = train_model(train_feats, model_type=model_type)
                y_pred = model.predict(test_feats)
                p = precision_score(y_test, y_pred, zero_division=0)
                tp = int(((y_test == 1) & (y_pred == 1)).sum())
                r = tp / len(test_true_pairs) if test_true_pairs else 0.0
                f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
                rows.append({
                    "noise_level": noise_level,
                    "model": model_type,
                    "precision": round(float(p), 4),
                    "recall": round(float(r), 4),
                    "f1": round(float(f1), 4),
                })

            df_a_test = df_a_m.loc[list(test_a)]
            df_b_test = df_b_m.loc[list({p[1] for p in test_feats.index})]
            for fn, name in [(baseline_b1, "B1"), (baseline_b2, "B2")]:
                res_b = fn(df_a_test, df_b_test, test_true_pairs)
                rows.append({
                    "noise_level": noise_level,
                    "model": name,
                    "precision": res_b["precision"],
                    "recall": res_b["recall"],
                    "f1": res_b["f1"],
                })

    df_out = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / "e04_noise_robustness.csv"
    df_out.to_csv(out_path, index=False)
    print("\nE4 Noise Robustness Results:")
    print(df_out.to_string(index=False))
    print(f"Saved to {out_path}")


if __name__ == "__main__":
    main()
