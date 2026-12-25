"""
Property-based and sensitivity tests for Section 3: Energy Model.
Verifies monotonicity, sub-additivity, empty-mask identity, sensor deduplication,
and Monte Carlo rank correlation stability.
"""

import numpy as np
import pytest

from sleepmo.energy.model import EnergyModel, energy_of
from sleepmo.features.registry import get_feature_registry


@pytest.fixture
def energy_model():
    return EnergyModel()


def test_empty_subset_zero_energy(energy_model):
    """Empty feature mask must consume exactly 0.0 energy."""
    empty_mask = np.zeros(energy_model.n_features, dtype=bool)
    assert energy_model.energy_of(empty_mask) == 0.0
    bd = energy_model.energy_breakdown(empty_mask)
    assert bd["total"] == 0.0
    assert bd["sensing"] == 0.0
    assert bd["preprocessing"] == 0.0
    assert bd["feature_compute"] == 0.0
    assert bd["inference"] == 0.0


def test_monotonicity(energy_model):
    """Adding a feature must never decrease total energy consumption."""
    rng = np.random.default_rng(42)
    n = energy_model.n_features

    for _ in range(30):
        # Generate random base mask
        base_mask = rng.choice([False, True], size=n, p=[0.7, 0.3])
        base_e = energy_model.energy_of(base_mask)

        # Pick inactive features to add
        inactive_indices = np.where(~base_mask)[0]
        if len(inactive_indices) == 0:
            continue

        add_idx = rng.choice(inactive_indices)
        superset_mask = base_mask.copy()
        superset_mask[add_idx] = True
        superset_e = energy_model.energy_of(superset_mask)

        assert superset_e >= base_e, f"Monotonicity violated: base={base_e}, superset={superset_e}"


def test_no_double_charged_sensors(energy_model):
    """Adding a second feature from the same sensor must not double the sensor's sensing power cost."""
    reg = get_feature_registry()
    ppg_indices = [i for i, name in enumerate(energy_model.feature_names) if reg.get_feature_meta(name)["sensor"] == "PPG"]
    assert len(ppg_indices) >= 2

    # Single PPG feature
    mask1 = np.zeros(energy_model.n_features, dtype=bool)
    mask1[ppg_indices[0]] = True
    bd1 = energy_model.energy_breakdown(mask1)

    # Two PPG features
    mask2 = np.zeros(energy_model.n_features, dtype=bool)
    mask2[ppg_indices[0]] = True
    mask2[ppg_indices[1]] = True
    bd2 = energy_model.energy_breakdown(mask2)

    # Sensing power must be identical because PPG sensor is only charged once
    assert np.isclose(bd1["sensing"], bd2["sensing"]), f"Sensor was double charged: {bd1['sensing']} vs {bd2['sensing']}"
    # But total should be >= due to per-feature compute
    assert bd2["total"] >= bd1["total"]


def test_shared_node_savings_subadditivity(energy_model):
    """
    Combined feature set must cost strictly less than naive additive sum of separate singleton sets.
    Demonstrates sub-additive savings from shared sensing and preprocessing nodes.
    """
    rng = np.random.default_rng(123)
    # Select random mask with ~8 features across modalities
    mask = rng.choice([False, True], size=energy_model.n_features, p=[0.8, 0.2])
    while np.sum(mask) < 4:
        mask = rng.choice([False, True], size=energy_model.n_features, p=[0.8, 0.2])

    structured_cost = energy_model.energy_of(mask)
    additive_cost = energy_model.compute_additive_cost(mask)

    # Structured cost must be strictly smaller than additive cost
    assert structured_cost < additive_cost, f"No subadditive savings: structured={structured_cost}, additive={additive_cost}"
    savings_pct = 100.0 * (additive_cost - structured_cost) / additive_cost
    assert savings_pct > 30.0, f"Expected >30% savings from shared nodes/sensing, got {savings_pct:.1f}%"


def test_monte_carlo_sensitivity(energy_model):
    """
    Monte Carlo sensitivity analysis: perturbing parameters by +/- 30% must maintain
    high rank correlation (Spearman rho > 0.90) across 50 random candidate subsets.
    """
    rng = np.random.default_rng(999)
    sample_masks = [
        rng.choice([False, True], size=energy_model.n_features, p=[0.6, 0.4])
        for _ in range(50)
    ]

    res = energy_model.monte_carlo_sensitivity(sample_masks, n_draws=100, perturbation_range=(0.7, 1.3), seed=42)
    assert res["mean_spearman_rho"] > 0.90, f"Rank correlation unstable: mean rho = {res['mean_spearman_rho']}"
    assert res["min_spearman_rho"] > 0.75, f"Minimum rank correlation too low: min rho = {res['min_spearman_rho']}"
    assert res["stamp"] == "RELATIVE UNITS, NOT mJ"


def test_convenience_function():
    """Verify top-level energy_of function."""
    mask = [1] + [0] * 39
    e = energy_of(mask)
    assert e > 0.0
