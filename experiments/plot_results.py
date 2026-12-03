"""
Generate evaluation figures from committed experiment CSV/JSON results.
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def plot_ml_baselines():
    csv_file = RESULTS_DIR / "e01_ml_baselines_synthetic_india.csv"
    if not csv_file.exists():
        print(f"Skipping baselines plot: {csv_file} not found.")
        return

    df = pd.read_csv(csv_file)
    df_melted = df.melt(
        id_vars=["model"],
        value_vars=["precision", "recall", "f1"],
        var_name="Metric",
        value_name="Score",
    )

    plt.figure(figsize=(10, 6))
    sns.barplot(data=df_melted, x="model", y="Score", hue="Metric", palette="viridis")
    plt.title("Model Performance Comparison (Synthetic India, 5-Fold CV)")
    plt.ylim(0, 1.1)
    plt.legend(loc="lower right")
    plt.tight_layout()

    out_path = RESULTS_DIR / "ml_baselines_f1.png"
    plt.savefig(out_path, dpi=300)
    print(f"Saved {out_path}")
    plt.close()


def plot_calibration():
    card_file = RESULTS_DIR / "model_card.json"
    if not card_file.exists():
        print(f"Skipping calibration plot: {card_file} not found.")
        return

    with open(card_file, "r") as f:
        data = json.load(f)

    calib = data.get("calibration_data", {})
    prob_true = calib.get("prob_true", [])
    prob_pred = calib.get("prob_pred", [])

    plt.figure(figsize=(7, 7))
    plt.plot(prob_pred, prob_true, marker="o", linewidth=2, label="Calibrated LightGBM")
    plt.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Perfectly Calibrated")
    plt.xlabel("Mean Predicted Probability")
    plt.ylabel("Fraction of True Matches")
    plt.title("Calibration Curve (Reliability Diagram)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    out_path = RESULTS_DIR / "calibration_curve.png"
    plt.savefig(out_path, dpi=300)
    print(f"Saved {out_path}")
    plt.close()


def plot_e3_importance():
    imp_file = RESULTS_DIR / "e03_feature_importance.csv"
    if not imp_file.exists():
        return
    df = pd.read_csv(imp_file).head(12).iloc[::-1]
    plt.figure(figsize=(9, 6))
    plt.barh(df["feature"], df["importance_mean"], xerr=df["importance_std"], color="#10b981")
    plt.xlabel("Permutation Importance (PR-AUC Drop)")
    plt.title("Top Features by Permutation Importance (E3)")
    plt.tight_layout()
    out_path = RESULTS_DIR / "e03_feature_importance.png"
    plt.savefig(out_path, dpi=300)
    print(f"Saved {out_path}")
    plt.close()


def plot_e4_noise():
    noise_file = RESULTS_DIR / "e04_noise_robustness.csv"
    if not noise_file.exists():
        return
    df = pd.read_csv(noise_file)
    plt.figure(figsize=(9, 6))
    sns.lineplot(data=df, x="noise_level", y="f1", hue="model", marker="o", linewidth=2)
    plt.title("F1 Score vs. Injected Noise Level (E4)")
    plt.xlabel("Noise Probability per Field")
    plt.ylabel("F1 Score")
    plt.ylim(0, 1.05)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    out_path = RESULTS_DIR / "e04_noise_curve.png"
    plt.savefig(out_path, dpi=300)
    print(f"Saved {out_path}")
    plt.close()


def plot_e5_tradeoff():
    sweep_file = RESULTS_DIR / "e05_threshold_sweep.csv"
    if not sweep_file.exists():
        return
    df = pd.read_csv(sweep_file)
    plt.figure(figsize=(8, 5))
    plt.plot(df["t_high"], df["auto_precision"], marker="o", label="Auto-Match Precision")
    plt.plot(df["t_high"], df["auto_recall"], marker="s", label="Auto-Match Recall")
    plt.plot(df["t_high"], df["review_rate"], marker="^", label="Review Queue Rate")
    plt.xlabel("Upper Match Threshold (T_high)")
    plt.ylabel("Rate / Score")
    plt.title("Threshold Trade-off: Precision, Recall & Review Rate (E5)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    out_path = RESULTS_DIR / "e05_review_tradeoff.png"
    plt.savefig(out_path, dpi=300)
    print(f"Saved {out_path}")
    plt.close()


def plot_e7_scalability():
    scale_file = RESULTS_DIR / "e07_scalability.csv"
    if not scale_file.exists():
        return
    df = pd.read_csv(scale_file)
    plt.figure(figsize=(8, 5))
    plt.plot(df["n_entities"], df["total_pipeline_s"], marker="o", linewidth=2, label="Total Pipeline (s)")
    plt.plot(df["n_entities"], df["blocking_s"], marker="s", linestyle="--", label="Blocking (s)")
    plt.plot(df["n_entities"], df["features_s"], marker="^", linestyle="--", label="Features (s)")
    plt.xlabel("Entities per Side (N)")
    plt.ylabel("Runtime (seconds)")
    plt.title("End-to-End Pipeline Scalability (E7)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    out_path = RESULTS_DIR / "e07_scalability.png"
    plt.savefig(out_path, dpi=300)
    print(f"Saved {out_path}")
    plt.close()


if __name__ == "__main__":
    try:
        sns.set_theme(style="whitegrid")
    except Exception:
        pass

    plot_ml_baselines()
    plot_calibration()
    plot_e3_importance()
    plot_e4_noise()
    plot_e5_tradeoff()
    plot_e7_scalability()
