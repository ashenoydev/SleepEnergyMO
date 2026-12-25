"""
Subject-grouped cross-validation splitter with stratification and leakage guards.
Supports 3-class (primary), 4-class, and 5-class target formulations.
"""

from typing import Dict, Generator, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from .guards import assert_no_row_overlap, assert_no_subject_overlap


def map_labels_to_task(labels: np.ndarray | pd.Series, task: str = "3class") -> np.ndarray:
    """
    Map raw 0..4 sleep stages to classification target.
    - 3class: 0=Wake, 1=NREM (N1+N2+N3), 2=REM
    - 4class: 0=Wake, 1=Light (N1+N2), 2=Deep (N3), 3=REM
    - 5class: 0=Wake, 1=N1, 2=N2, 3=N3, 4=REM
    """
    arr = np.array(labels, dtype=int)
    if task == "3class":
        # 0 -> 0 (Wake)
        # 1, 2, 3 -> 1 (NREM)
        # 4 -> 2 (REM)
        mapped = np.zeros_like(arr)
        mapped[arr == 0] = 0
        mapped[(arr == 1) | (arr == 2) | (arr == 3)] = 1
        mapped[arr == 4] = 2
        return mapped
    elif task == "4class":
        # 0 -> 0 (Wake)
        # 1, 2 -> 1 (Light)
        # 3 -> 2 (Deep)
        # 4 -> 3 (REM)
        mapped = np.zeros_like(arr)
        mapped[arr == 0] = 0
        mapped[(arr == 1) | (arr == 2)] = 1
        mapped[arr == 3] = 2
        mapped[arr == 4] = 3
        return mapped
    elif task == "5class":
        return arr
    else:
        raise ValueError(f"Unknown task formulation: {task}")


def get_outer_folds(
    df: pd.DataFrame,
    n_folds: int = 5,
    seed: int = 42,
    task: str = "3class",
) -> List[Tuple[np.ndarray, np.ndarray]]:
    """
    Generate 5 outer subject-grouped cross-validation folds.
    Strictly guarantees zero subject overlap between train and test.
    """
    if "subject_id" not in df.columns:
        raise ValueError("DataFrame must contain 'subject_id' for subject-grouped CV.")

    subjects = df["subject_id"].values
    y = map_labels_to_task(df["label"].values, task=task)

    # Use StratifiedGroupKFold to balance class proportions across folds while grouping by subject
    sgkf = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    folds = []

    for fold_idx, (train_idx, test_idx) in enumerate(sgkf.split(df, y, groups=subjects)):
        train_subjs = set(df.iloc[train_idx]["subject_id"].unique())
        test_subjs = set(df.iloc[test_idx]["subject_id"].unique())

        # Guard against contamination
        assert_no_subject_overlap(train_subjs, test_subjs)
        assert_no_row_overlap(train_idx, test_idx)

        folds.append((train_idx, test_idx))

    return folds


def get_inner_folds(
    train_df: pd.DataFrame,
    n_folds: int = 3,
    subsample_fraction: float = 0.33,
    seed: int = 42,
    task: str = "3class",
) -> List[Tuple[np.ndarray, np.ndarray]]:
    """
    Generate 3 inner subject-grouped folds for search evaluation.
    Subsamples rows per subject to maintain budget constraints.
    """
    df = train_df.reset_index(drop=True)
    subjects = df["subject_id"].values
    y = map_labels_to_task(df["label"].values, task=task)

    sgkf = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    inner_folds = []

    for train_idx, val_idx in sgkf.split(df, y, groups=subjects):
        train_subjs = set(df.iloc[train_idx]["subject_id"].unique())
        val_subjs = set(df.iloc[val_idx]["subject_id"].unique())
        assert_no_subject_overlap(train_subjs, val_subjs)

        # Apply subsampling on training portion to meet inner fitness speed constraints
        if subsample_fraction < 1.0:
            rng = np.random.default_rng(seed)
            sub_size = max(50, int(len(train_idx) * subsample_fraction))
            train_idx = rng.choice(train_idx, size=sub_size, replace=False)

        inner_folds.append((train_idx, val_idx))

    return inner_folds
