"""Feature registry loader, validator, and metadata lookup."""
import yaml
from pathlib import Path
from typing import Any, Dict, List, Set, Optional

from sleepmo.io.paths import CONFIGS_DIR


class FeatureRegistry:
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or (CONFIGS_DIR / "features" / "registry.yaml")
        if not self.config_path.exists():
            raise FileNotFoundError(f"Feature registry not found: {self.config_path}")
        with open(self.config_path, "r") as f:
            self.data = yaml.safe_load(f)
        self.features: Dict[str, Dict[str, Any]] = self.data.get("features", {})
        self._validate()

    def _validate(self) -> None:
        """Validate structure and fields of all registered features."""
        required_keys = {"sensor", "group", "preprocessing_nodes", "causal_ok", "ops_estimate"}
        for name, meta in self.features.items():
            missing = required_keys - set(meta.keys())
            if missing:
                raise ValueError(f"Feature '{name}' missing required fields: {missing}")
            if not isinstance(meta["preprocessing_nodes"], list):
                raise ValueError(f"Feature '{name}' preprocessing_nodes must be a list")
            if not isinstance(meta["causal_ok"], bool):
                raise ValueError(f"Feature '{name}' causal_ok must be boolean")

    def get_feature_names(self) -> List[str]:
        """Return list of all feature names in canonical order."""
        return list(self.features.keys())

    def get_feature_meta(self, name: str) -> Dict[str, Any]:
        """Return metadata dictionary for a specific feature."""
        if name not in self.features:
            raise KeyError(f"Feature '{name}' not found in registry")
        return self.features[name]

    def get_sensors_for_features(self, feature_names: List[str]) -> Set[str]:
        """Return set of unique physical sensors required for a list of features."""
        sensors = set()
        for f in feature_names:
            if f in self.features:
                s = self.features[f]["sensor"]
                if s == "CROSS":
                    sensors.update(["PPG", "ACC"])
                else:
                    sensors.add(s)
        return sensors

    def get_preprocessing_nodes_for_features(self, feature_names: List[str]) -> Set[str]:
        """Return set of unique preprocessing nodes required for a list of features."""
        nodes = set()
        for f in feature_names:
            if f in self.features:
                nodes.update(self.features[f]["preprocessing_nodes"])
        return nodes

    def total_ops_for_features(self, feature_names: List[str]) -> int:
        """Sum estimated operations for a list of features."""
        return sum(self.features[f]["ops_estimate"] for f in feature_names if f in self.features)


def get_feature_registry() -> FeatureRegistry:
    """Return default FeatureRegistry instance."""
    return FeatureRegistry()
