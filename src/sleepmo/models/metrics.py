"""
Sleep staging performance and clinical night-level metrics.
Computes Cohen's Kappa, Macro-F1, per-class F1, and night-level TST/SE/SOL/WASO
using mathematically identical definitions for ground-truth and predictions.
"""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix, f1_score


def compute_classification_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    task: str = "3class",
) -> Dict[str, Any]:
    """Compute standard chance-adjusted and multi-class classification metrics."""
    kappa = float(cohen_kappa_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    per_class_f1 = [float(v) for v in f1_score(y_true, y_pred, average=None, zero_division=0)]
    cm = confusion_matrix(y_true, y_pred).tolist()

    return {
        "kappa": kappa,
        "macro_f1": macro_f1,
        "per_class_f1": per_class_f1,
        "confusion_matrix": cm,
        "n_samples": len(y_true),
        "task": task,
    }


def compute_single_night_parameters(
    labels: np.ndarray,
    epoch_duration_min: float = 0.5,
) -> Dict[str, float]:
    """
    Compute TST, SE, SOL, and WASO for a single night's sequence of stage labels.
    - Wake is label 0. Sleep is any label > 0.
    """
    total_epochs = len(labels)
    if total_epochs == 0:
        return {"TST": 0.0, "SE": 0.0, "SOL": 0.0, "WASO": 0.0, "TIB": 0.0}

    tib_min = total_epochs * epoch_duration_min
    sleep_mask = labels > 0
    tst_min = float(np.sum(sleep_mask) * epoch_duration_min)
    se_pct = float(100.0 * tst_min / max(0.001, tib_min))

    # Sleep onset: index of first sleep epoch
    sleep_indices = np.where(sleep_mask)[0]
    if len(sleep_indices) == 0:
        # No sleep recorded
        return {
            "TST": 0.0,
            "SE": 0.0,
            "SOL": float(tib_min),
            "WASO": 0.0,
            "TIB": float(tib_min),
        }

    first_sleep_idx = int(sleep_indices[0])
    last_sleep_idx = int(sleep_indices[-1])
    sol_min = float(first_sleep_idx * epoch_duration_min)

    # WASO: wake epochs strictly between first and last sleep epoch
    if last_sleep_idx > first_sleep_idx:
        sleep_period = labels[first_sleep_idx : last_sleep_idx + 1]
        waso_epochs = int(np.sum(sleep_period == 0))
        waso_min = float(waso_epochs * epoch_duration_min)
    else:
        waso_min = 0.0

    return {
        "TST": tst_min,
        "SE": se_pct,
        "SOL": sol_min,
        "WASO": waso_min,
        "TIB": tib_min,
    }


def evaluate_cohort_night_metrics(
    df: pd.DataFrame,
    y_true_col: str = "y_true",
    y_pred_col: str = "y_pred",
    subject_id_col: str = "subject_id",
) -> Dict[str, Any]:
    """
    Evaluate night-level metrics across all subjects in the evaluation dataframe.
    Computes true vs predicted metrics and returns MAE, bias (mean error), and correlation.
    """
    tst_errors, se_errors, sol_errors, waso_errors = [], [], [], []
    tst_biases, se_biases, sol_biases, waso_biases = [], [], [], []

    subject_metrics = []

    for sid, group in df.groupby(subject_id_col):
        # Sort chronologically if epoch_idx exists
        if "epoch_idx" in group.columns:
            group = group.sort_values("epoch_idx")

        y_true = group[y_true_col].values
        y_pred = group[y_pred_col].values

        true_night = compute_single_night_parameters(y_true)
        pred_night = compute_single_night_parameters(y_pred)

        d_tst = pred_night["TST"] - true_night["TST"]
        d_se = pred_night["SE"] - true_night["SE"]
        d_sol = pred_night["SOL"] - true_night["SOL"]
        d_waso = pred_night["WASO"] - true_night["WASO"]

        tst_errors.append(abs(d_tst))
        se_errors.append(abs(d_se))
        sol_errors.append(abs(d_sol))
        waso_errors.append(abs(d_waso))

        tst_biases.append(d_tst)
        se_biases.append(d_se)
        sol_biases.append(d_sol)
        waso_biases.append(d_waso)

        subject_metrics.append({
            "subject_id": sid,
            "true": true_night,
            "pred": pred_night,
        })

    return {
        "TST_mae_min": float(np.mean(tst_errors)) if tst_errors else 0.0,
        "TST_bias_min": float(np.mean(tst_biases)) if tst_biases else 0.0,
        "SE_mae_pct": float(np.mean(se_errors)) if se_errors else 0.0,
        "SE_bias_pct": float(np.mean(se_biases)) if se_biases else 0.0,
        "SOL_mae_min": float(np.mean(sol_errors)) if sol_errors else 0.0,
        "SOL_bias_min": float(np.mean(sol_biases)) if sol_biases else 0.0,
        "WASO_mae_min": float(np.mean(waso_errors)) if waso_errors else 0.0,
        "WASO_bias_min": float(np.mean(waso_biases)) if waso_biases else 0.0,
        "n_subjects": len(subject_metrics),
        "subject_details": subject_metrics,
    }
