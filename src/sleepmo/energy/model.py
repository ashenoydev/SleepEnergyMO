"""
Energy cost model for wearable sleep staging.
Evaluates sensing, shared preprocessing, feature compute, and inference costs.
Strictly stamped as: RELATIVE UNITS, NOT mJ (ANALYTICAL_ESTIMATE).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
import numpy as np
import yaml

from sleepmo.features.registry import FeatureRegistry, get_feature_registry
from sleepmo.io.paths import get_paths


class EnergyModel:
    """
    Computes energy consumption for a given feature selection mask.
    Enforces group-structured sub-additivity:
    - Sensing is charged once per active physical sensor.
    - Shared preprocessing nodes are charged once per sensor across the night.
    - Feature compute is charged per active feature.
    - Inference cost is charged when any feature is active.
    """

    def __init__(self, config_dict: Optional[Dict[str, Any]] = None, config_path: Optional[Path] = None):
        if config_dict is not None:
            self.config = config_dict
        elif config_path is not None:
            with open(config_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
        else:
            default_cfg = Path(__file__).resolve().parents[3] / "configs" / "energy" / "relative_units.yaml"
            with open(default_cfg, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)

        self.registry: FeatureRegistry = get_feature_registry()
        self.feature_names: List[str] = self.registry.get_feature_names()
        self.n_features: int = len(self.feature_names)
        self.stamp: str = self.config.get("stamp", "RELATIVE UNITS, NOT mJ")

        # Parsing costs
        self.sensor_power: Dict[str, float] = {
            s: float(data.get("power_relative", 0.0))
            for s, data in self.config.get("sensors", {}).items()
        }
        self.preproc_costs: Dict[str, float] = {
            node: float(data.get("cost_relative", 0.0))
            for node, data in self.config.get("preprocessing", {}).items()
        }
        self.feat_compute_costs: Dict[str, float] = {
            grp: float(cost)
            for grp, cost in self.config.get("feature_compute", {}).items()
        }
        self.inference_cost_per_epoch: float = float(
            self.config.get("inference", {}).get("lightgbm_per_epoch", 0.001)
        )

    def energy_of(
        self,
        mask: Sequence[int | bool],
        night_hours: float = 8.0,
        epoch_seconds: int = 30,
    ) -> float:
        """
        Total estimated energy consumption for a binary mask across night_hours.
        Returns 0.0 for an empty mask.
        """
        breakdown = self.energy_breakdown(mask, night_hours=night_hours, epoch_seconds=epoch_seconds)
        return float(breakdown["total"])

    def energy_breakdown(
        self,
        mask: Sequence[int | bool],
        night_hours: float = 8.0,
        epoch_seconds: int = 30,
    ) -> Dict[str, Any]:
        """
        Compute full energy breakdown into sensing, preprocessing, compute, and inference.
        """
        mask_arr = np.array(mask, dtype=bool)
        if len(mask_arr) != self.n_features:
            raise ValueError(f"Mask length {len(mask_arr)} does not match registry features {self.n_features}")

        if not np.any(mask_arr):
            return {
                "sensing": 0.0,
                "preprocessing": 0.0,
                "feature_compute": 0.0,
                "inference": 0.0,
                "total": 0.0,
                "active_features": [],
                "active_sensors": [],
                "active_preproc_nodes": [],
                "stamp": self.stamp,
            }

        night_epochs = int((night_hours * 3600.0) / epoch_seconds)
        active_features = [self.feature_names[i] for i, m in enumerate(mask_arr) if m]

        # 1. Determine active physical sensors
        active_sensors: Set[str] = set()
        active_preproc_pairs: Set[Tuple[str, str]] = set()  # (node, sensor) pairs

        for feat in active_features:
            meta = self.registry.get_feature_meta(feat)
            sns = meta.get("sensor", "")
            if sns == "CROSS":
                # Cross-correlation requires both PPG and ACC
                active_sensors.add("PPG")
                active_sensors.add("ACC")
            elif sns:
                active_sensors.add(sns)

            # Preprocessing nodes required by this feature
            nodes = meta.get("preprocessing_nodes", [])
            for node in nodes:
                # Preprocessing node charged once per relevant sensor
                if sns == "CROSS":
                    active_preproc_pairs.add((node, "PPG"))
                    active_preproc_pairs.add((node, "ACC"))
                else:
                    active_preproc_pairs.add((node, sns))

        # 1. Sensing Cost: charged per active sensor across the night duration
        sensing_cost = sum(self.sensor_power.get(s, 0.0) * night_hours for s in active_sensors)

        # 2. Preprocessing Cost: charged once per (node, sensor) per epoch
        preproc_cost = sum(
            self.preproc_costs.get(node, 0.005) * night_epochs
            for node, _ in active_preproc_pairs
        )

        # 3. Per-feature Compute Cost: charged per active feature per epoch
        feat_compute_cost = 0.0
        for feat in active_features:
            meta = self.registry.get_feature_meta(feat)
            grp = meta.get("group", "time_domain")
            c = self.feat_compute_costs.get(grp, 0.001)
            feat_compute_cost += c * night_epochs

        # 4. Model Inference Cost: charged once per epoch if any feature is active
        inference_cost = self.inference_cost_per_epoch * night_epochs

        total = sensing_cost + preproc_cost + feat_compute_cost + inference_cost

        return {
            "sensing": float(sensing_cost),
            "preprocessing": float(preproc_cost),
            "feature_compute": float(feat_compute_cost),
            "inference": float(inference_cost),
            "total": float(total),
            "active_features": active_features,
            "active_sensors": sorted(list(active_sensors)),
            "active_preproc_nodes": sorted(list({node for node, _ in active_preproc_pairs})),
            "stamp": self.stamp,
        }

    def compute_additive_cost(
        self,
        mask: Sequence[int | bool],
        night_hours: float = 8.0,
        epoch_seconds: int = 30,
    ) -> float:
        """
        Compute naive additive energy (sum of individual singleton feature costs).
        Demonstrates sub-additive savings from shared sensing and preprocessing.
        """
        mask_arr = np.array(mask, dtype=bool)
        if not np.any(mask_arr):
            return 0.0

        total_additive = 0.0
        for i, m in enumerate(mask_arr):
            if m:
                single_mask = np.zeros(self.n_features, dtype=bool)
                single_mask[i] = True
                total_additive += self.energy_of(single_mask, night_hours=night_hours, epoch_seconds=epoch_seconds)

        return float(total_additive)

    def monte_carlo_sensitivity(
        self,
        sample_masks: List[np.ndarray],
        n_draws: int = 200,
        perturbation_range: Tuple[float, float] = (0.7, 1.3),
        seed: int = 42,
    ) -> Dict[str, Any]:
        """
        Monte Carlo sensitivity analysis perturbing energy parameters by +/- 30-50%.
        Evaluates rank correlation (Spearman rho) across parameter perturbations.
        """
        rng = np.random.default_rng(seed)
        base_energies = np.array([self.energy_of(m) for m in sample_masks])

        # Avoid trivial correlation on all-zero or identical energies
        if np.all(base_energies == base_energies[0]):
            return {"mean_spearman_rho": 1.0, "min_spearman_rho": 1.0, "p95_spearman_rho": 1.0}

        rhos = []
        low_bound, high_bound = perturbation_range

        for _ in range(n_draws):
            perturbed_cfg = yaml.safe_load(yaml.dump(self.config))
            # Perturb sensor power
            for s in perturbed_cfg.get("sensors", {}):
                factor = rng.uniform(low_bound, high_bound)
                perturbed_cfg["sensors"][s]["power_relative"] *= factor

            # Perturb preprocessing
            for p in perturbed_cfg.get("preprocessing", {}):
                factor = rng.uniform(low_bound, high_bound)
                perturbed_cfg["preprocessing"][p]["cost_relative"] *= factor

            # Perturb compute
            for c in perturbed_cfg.get("feature_compute", {}):
                factor = rng.uniform(low_bound, high_bound)
                perturbed_cfg["feature_compute"][c] *= factor

            perturbed_model = EnergyModel(config_dict=perturbed_cfg)
            pert_energies = np.array([perturbed_model.energy_of(m) for m in sample_masks])

            # Spearman rank correlation
            from scipy.stats import spearmanr
            rho, _ = spearmanr(base_energies, pert_energies)
            if not np.isnan(rho):
                rhos.append(float(rho))

        rhos_arr = np.array(rhos)
        return {
            "mean_spearman_rho": float(np.mean(rhos_arr)),
            "std_spearman_rho": float(np.std(rhos_arr)),
            "min_spearman_rho": float(np.min(rhos_arr)),
            "p05_spearman_rho": float(np.percentile(rhos_arr, 5)),
            "p95_spearman_rho": float(np.percentile(rhos_arr, 95)),
            "n_draws": len(rhos),
            "stamp": self.stamp,
        }


def energy_of(
    mask: Sequence[int | bool],
    config_path: Optional[Path] = None,
    night_hours: float = 8.0,
) -> float:
    """Convenience top-level function matching specification interface."""
    model = EnergyModel(config_path=config_path)
    return model.energy_of(mask, night_hours=night_hours)
