"""
LightGBM classifier wrapper configured for sleep staging.
Natively handles missing values (NaN) with balanced class weights.
"""

from typing import Any, Dict, Optional
import lightgbm as lgb
import numpy as np


def get_sleep_classifier(
    task: str = "3class",
    n_estimators: int = 60,
    num_leaves: int = 31,
    learning_rate: float = 0.08,
    random_state: int = 42,
    n_jobs: int = 4,
) -> lgb.LGBMClassifier:
    """Construct configured LightGBM classifier with balanced class weighting."""
    clf = lgb.LGBMClassifier(
        n_estimators=n_estimators,
        num_leaves=num_leaves,
        learning_rate=learning_rate,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=n_jobs,
        verbosity=-1,
        force_col_wise=True,
    )
    return clf


def fit_and_evaluate(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    task: str = "3class",
    n_estimators: int = 60,
    random_state: int = 42,
    n_jobs: int = 4,
) -> Dict[str, Any]:
    """Train LightGBM on training set and return predictions and evaluation metrics."""
    from .metrics import compute_classification_metrics

    clf = get_sleep_classifier(
        task=task,
        n_estimators=n_estimators,
        random_state=random_state,
        n_jobs=n_jobs,
    )
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    metrics = compute_classification_metrics(y_test, y_pred, task=task)
    metrics["model"] = clf
    metrics["y_pred"] = y_pred
    return metrics
