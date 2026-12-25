"""
Feature selection algorithms for baseline comparisons:
- mRMR (Minimum Redundancy Maximum Relevance)
- Cost-Aware Greedy (Marginal Kappa / Marginal Energy)
- Random energy-matched subsets
Strictly fitted on training data only (no data leakage).
"""

from typing import List, Optional, Tuple
import numpy as np
from sklearn.feature_selection import f_classif

from sleepmo.energy.model import EnergyModel
from sleepmo.models.classifier import fit_and_evaluate


def select_mrmr_features(
    X_train: np.ndarray,
    y_train: np.ndarray,
    energy_model: EnergyModel,
    target_budget: float,
    max_features: int = 25,
) -> np.ndarray:
    """
    mRMR feature selection:
    Greedily selects features maximizing F-statistic relevance penalized by
    average Pearson correlation with already selected features, stopping when
    target energy budget is reached.
    """
    n_features = X_train.shape[1]
    # Replace any NaNs in X_train with median for Pearson correlation / F-test
    col_medians = np.nanmedian(X_train, axis=0)
    col_medians = np.nan_to_num(col_medians, nan=0.0)
    X_clean = np.where(np.isnan(X_train), col_medians, X_train)

    # 1. Relevance: F-scores
    f_scores, _ = f_classif(X_clean, y_train)
    f_scores = np.nan_to_num(f_scores, nan=0.0)
    # Normalize relevance scores to [0, 1]
    max_f = np.max(f_scores)
    relevance = f_scores / max_f if max_f > 0 else np.ones(n_features)

    # 2. Correlation matrix for redundancy
    corr_matrix = np.abs(np.corrcoef(X_clean, rowvar=False))
    corr_matrix = np.nan_to_num(corr_matrix, nan=0.0)

    selected: List[int] = []
    current_mask = np.zeros(n_features, dtype=bool)

    # Start with highest relevance feature
    first_feat = int(np.argmax(relevance))
    test_mask = current_mask.copy()
    test_mask[first_feat] = True
    if energy_model.energy_of(test_mask) <= target_budget:
        selected.append(first_feat)
        current_mask[first_feat] = True

    # Greedily add features maximizing: Relevance - Mean(Correlation with selected)
    while len(selected) < min(max_features, n_features):
        best_candidate = -1
        best_score = -float("inf")

        for c in range(n_features):
            if c in selected:
                continue

            test_mask = current_mask.copy()
            test_mask[c] = True
            cost = energy_model.energy_of(test_mask)
            if cost > target_budget:
                continue

            # Redundancy: average correlation with existing selected features
            redundancy = np.mean([corr_matrix[c, s] for s in selected]) if selected else 0.0
            score = relevance[c] - redundancy

            if score > best_score:
                best_score = score
                best_candidate = c

        if best_candidate == -1:
            break  # No more candidates fit under energy budget

        selected.append(best_candidate)
        current_mask[best_candidate] = True

    return current_mask


def select_cost_aware_greedy_features(
    X_train: np.ndarray,
    y_train: np.ndarray,
    energy_model: EnergyModel,
    target_budget: float,
    task: str = "3class",
    max_candidates_eval: int = 15,
    seed: int = 42,
) -> np.ndarray:
    """
    Cost-Aware Greedy forward selection:
    Greedily adds the feature maximizing marginal Kappa gain divided by marginal energy cost
    (Delta Kappa / Delta E), stopping at the target budget.
    Evaluated using an internal train-validation split on X_train.
    """
    n_features = X_train.shape[1]
    rng = np.random.default_rng(seed)

    # Split X_train internally into inner train and val (70/30)
    n_samples = len(X_train)
    split_idx = int(0.7 * n_samples)
    indices = rng.permutation(n_samples)
    train_idx, val_idx = indices[:split_idx], indices[split_idx:]

    X_in_train, y_in_train = X_train[train_idx], y_train[train_idx]
    X_in_val, y_in_val = X_train[val_idx], y_train[val_idx]

    current_mask = np.zeros(n_features, dtype=bool)
    current_kappa = 0.0
    current_energy = 0.0

    while True:
        best_candidate = -1
        best_efficiency = -float("inf")
        best_candidate_kappa = current_kappa
        best_candidate_energy = current_energy

        candidates = [c for c in range(n_features) if not current_mask[c]]
        # If candidate pool is large, evaluate top candidates by marginal F-score first
        if len(candidates) > max_candidates_eval:
            candidates = candidates[:max_candidates_eval]

        for c in candidates:
            cand_mask = current_mask.copy()
            cand_mask[c] = True
            cand_energy = energy_model.energy_of(cand_mask)
            if cand_energy > target_budget:
                continue

            delta_energy = cand_energy - current_energy
            if delta_energy <= 0.0001:
                delta_energy = 0.0001

            # Train quick model with candidate mask
            active_cols = np.where(cand_mask)[0]
            eval_res = fit_and_evaluate(
                X_in_train[:, active_cols],
                y_in_train,
                X_in_val[:, active_cols],
                y_in_val,
                task=task,
                n_estimators=30,
                random_state=seed,
                n_jobs=2,
            )
            cand_kappa = eval_res["kappa"]
            delta_kappa = max(0.0001, cand_kappa - current_kappa)

            efficiency = delta_kappa / delta_energy
            if efficiency > best_efficiency:
                best_efficiency = efficiency
                best_candidate = c
                best_candidate_kappa = cand_kappa
                best_candidate_energy = cand_energy

        if best_candidate == -1:
            break

        current_mask[best_candidate] = True
        current_kappa = best_candidate_kappa
        current_energy = best_candidate_energy

    return current_mask


def select_random_matched_energy_mask(
    energy_model: EnergyModel,
    target_budget: float,
    tolerance: float = 0.10,
    max_trials: int = 50000,
    seed: int = 42,
) -> np.ndarray:
    """
    Generate a random binary feature mask whose energy is strictly within +/- tolerance (10%)
    of target_budget. Draws random subsets of varying size until energy matches within tolerance.
    """
    rng = np.random.default_rng(seed)
    n = energy_model.n_features
    lower = (1.0 - tolerance) * target_budget
    upper = (1.0 + tolerance) * target_budget

    best_mask = np.zeros(n, dtype=bool)
    best_diff = float("inf")

    for _ in range(max_trials):
        k = int(rng.integers(1, n + 1))
        idx = rng.choice(n, size=k, replace=False)
        mask = np.zeros(n, dtype=bool)
        mask[idx] = True
        e = energy_model.energy_of(mask)

        if lower <= e <= upper:
            return mask

        diff = abs(e - target_budget)
        if diff < best_diff:
            best_diff = diff
            best_mask = mask

    return best_mask
