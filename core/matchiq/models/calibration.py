"""
Calibration utilities for models.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def compute_calibration_curve(y_true, y_prob, n_bins=10):
    """
    Computes calibration curve.
    Returns (prob_true, prob_pred).
    """
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=n_bins, strategy="uniform")
    return prob_true, prob_pred


def compute_calibration_metrics(y_true, y_prob) -> dict[str, float]:
    """Compute Brier score, PR-AUC, and ROC-AUC on evaluated pairs."""
    y_true_arr = np.asarray(y_true)
    y_prob_arr = np.asarray(y_prob)
    return {
        "brier_score": round(float(brier_score_loss(y_true_arr, y_prob_arr)), 6),
        "pr_auc": round(float(average_precision_score(y_true_arr, y_prob_arr)), 6),
        "roc_auc": round(float(roc_auc_score(y_true_arr, y_prob_arr)), 6),
    }


def select_thresholds(
    y_true,
    y_prob,
    target_precision_high: float = 0.98,
    target_recall_low: float = 0.99,
    min_upper_thresh: float = 0.80,
    max_lower_thresh: float = 0.45,
) -> tuple[float, float]:
    """
    Selects two thresholds on validation predictions for a 3-way decision:
      - upper_thresh: confidence threshold for auto-accept (MATCH), >= min_upper_thresh,
        optimizing for precision >= target_precision_high.
      - lower_thresh: confidence threshold below which pairs are NON-MATCH, <= max_lower_thresh,
        optimizing for recall >= target_recall_low.
      - Between lower_thresh and upper_thresh is the REVIEW region.
    """
    y_true_arr = np.asarray(y_true)
    y_prob_arr = np.asarray(y_prob)
    thresholds = np.linspace(0.05, 0.99, 95)

    upper_thresh = 0.90
    for t in sorted(thresholds):
        if t < min_upper_thresh:
            continue
        preds = (y_prob_arr >= t).astype(int)
        tp = ((preds == 1) & (y_true_arr == 1)).sum()
        fp = ((preds == 1) & (y_true_arr == 0)).sum()
        if (tp + fp) == 0:
            continue
        prec = tp / (tp + fp)
        if prec >= target_precision_high:
            upper_thresh = round(float(t), 2)
            break

    lower_thresh = 0.20
    total_true = y_true_arr.sum()
    for t in sorted(thresholds, reverse=True):
        if t > min(max_lower_thresh, upper_thresh - 0.10):
            continue
        preds = (y_prob_arr >= t).astype(int)
        tp = ((preds == 1) & (y_true_arr == 1)).sum()
        rec = tp / total_true if total_true > 0 else 0.0
        if rec >= target_recall_low:
            lower_thresh = round(float(t), 2)
            break

    lower_thresh = min(lower_thresh, round(upper_thresh - 0.10, 2))
    return float(lower_thresh), float(upper_thresh)


def sweep_review_tradeoff(y_true, y_prob, lower_thresh: float) -> pd.DataFrame:
    """Sweep upper match threshold and record auto-match precision, recall, and review rate."""
    y_true_arr = np.asarray(y_true)
    y_prob_arr = np.asarray(y_prob)
    n_total = len(y_true_arr)
    total_true = int(y_true_arr.sum())
    rows = []

    for t_high in np.round(np.linspace(max(lower_thresh + 0.05, 0.50), 0.99, 20), 3):
        auto_match = y_prob_arr >= t_high
        in_review = (y_prob_arr >= lower_thresh) & (y_prob_arr < t_high)

        tp_auto = int(((auto_match) & (y_true_arr == 1)).sum())
        fp_auto = int(((auto_match) & (y_true_arr == 0)).sum())
        tp_retained = int((((auto_match | in_review)) & (y_true_arr == 1)).sum())

        auto_prec = tp_auto / (tp_auto + fp_auto) if (tp_auto + fp_auto) > 0 else 1.0
        auto_rec = tp_auto / total_true if total_true > 0 else 0.0
        retained_rec = tp_retained / total_true if total_true > 0 else 0.0
        review_rate = float(in_review.sum() / n_total) if n_total > 0 else 0.0

        rows.append({
            "t_low": round(float(lower_thresh), 3),
            "t_high": float(t_high),
            "auto_precision": round(auto_prec, 4),
            "auto_recall": round(auto_rec, 4),
            "retained_recall": round(retained_rec, 4),
            "review_rate": round(review_rate, 4),
            "n_review": int(in_review.sum()),
        })

    return pd.DataFrame(rows)
