"""
Experiment E7: Scalability Benchmark.
Measures blocking, feature extraction, and LightGBM inference runtime,
candidate counts, and reduction ratio across 2k, 10k, 25k, and 50k records per side.
"""
from __future__ import annotations

import json
import pickle
import resource
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from matchiq.blocking.rules import block_exact, block_name_key, block_token, combine_blocks
from matchiq.features.builder import build_features
from matchiq.io.loader import load_csv
from matchiq.mapping import apply_mapping
from matchiq.resolution import resolve_one_to_one
from matchiq.synthetic.generator import GeneratorConfig, generate

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "experiments" / "results"
CORE_MODEL_DIR = PROJECT_ROOT / "core" / "matchiq" / "models"


def _peak_rss_mb() -> float:
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports ru_maxrss in bytes, Linux in kilobytes
    if sys.platform == "darwin":
        return round(rss / (1024 * 1024), 2)
    return round(rss / 1024, 2)


def main():
    print("Running E7: Scalability Benchmark (default production blockers without TF-IDF)...")
    sizes = [2000, 10000, 25000, 50000]
    mapping = {
        "name":     {"a": ["name"],     "b": ["name"]},
        "phone":    {"a": ["phone"],    "b": ["phone"]},
        "email":    {"a": ["email"],    "b": ["email"]},
        "address":  {"a": ["address"],  "b": ["address"]},
        "city":     {"a": ["city"],     "b": ["city"]},
        "postcode": {"a": ["postcode"], "b": ["postcode"]},
    }

    with open(CORE_MODEL_DIR / "model.pkl", "rb") as f:
        model = pickle.load(f)
    with open(CORE_MODEL_DIR / "model_card.json", "r") as f:
        card = json.load(f)
    feature_cols = card["features"]
    t_review = float(card["thresholds"]["review"])

    rows = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for n in sizes:
            print(f"\nBenchmarking n_entities={n}...")
            out_dir = Path(tmpdir) / f"scale_{n}"
            cfg = GeneratorConfig(n_entities=n, overlap_frac=0.70, noise_level=0.25, seed=42)
            generate(cfg, out_dir=out_dir)

            t0 = time.perf_counter()
            df_a = load_csv(out_dir / "A.csv").set_index("rec_id")
            df_b = load_csv(out_dir / "B.csv").set_index("rec_id")
            df_a_m = apply_mapping(df_a, mapping, side="a")
            df_b_m = apply_mapping(df_b, mapping, side="b")
            t_map = time.perf_counter() - t0

            t0 = time.perf_counter()
            candidates = combine_blocks(
                block_exact(df_a_m, df_b_m, "_norm_phone"),
                block_exact(df_a_m, df_b_m, "_norm_email"),
                block_name_key(df_a_m, df_b_m, "_norm_name", "_norm_city"),
                block_token(df_a_m, df_b_m, ["_norm_name", "_norm_address"], max_block_size=1000),
            )
            t_block = time.perf_counter() - t0

            t0 = time.perf_counter()
            feats = build_features(df_a_m, df_b_m, candidates)
            t_feat = time.perf_counter() - t0

            t0 = time.perf_counter()
            for col in feature_cols:
                if col not in feats.columns:
                    feats[col] = np.nan
            X = feats[feature_cols].astype(float)
            feats["probability"] = model.predict_proba(X)[:, 1]
            resolved = resolve_one_to_one(feats.reset_index(), lower_threshold=t_review)
            t_score = time.perf_counter() - t0

            total_possible = len(df_a_m) * len(df_b_m)
            rr = 1.0 - (len(candidates) / total_possible) if total_possible else 0.0
            total_s = t_map + t_block + t_feat + t_score

            rows.append({
                "n_entities": n,
                "n_A": len(df_a_m),
                "n_B": len(df_b_m),
                "candidates": len(candidates),
                "reduction_ratio": round(rr, 6),
                "resolved_pairs": len(resolved),
                "map_norm_s": round(t_map, 3),
                "blocking_s": round(t_block, 3),
                "features_s": round(t_feat, 3),
                "score_resolve_s": round(t_score, 3),
                "total_pipeline_s": round(total_s, 3),
                "peak_rss_mb": _peak_rss_mb(),
            })

    df_res = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / "e07_scalability.csv"
    df_res.to_csv(out_path, index=False)
    print("\nE7 Scalability Results:")
    print(df_res.to_string(index=False))
    print(f"Saved to {out_path}")


if __name__ == "__main__":
    main()
