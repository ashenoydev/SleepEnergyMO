"""
Unified epoch feature extractor tying together PPG, ACC, EDA, and TEMP modules.
Ensures 100% adherence to feature registry specifications.
"""

from typing import Any, Dict, List, Optional
import numpy as np

from .acc import extract_acc_features
from .eda_temp import extract_eda_temp_cross_features
from .ppg import extract_ppg_features
from .registry import get_feature_registry


def extract_epoch_features(
    epoch_dict: Dict[str, Any],
    fs: float = 64.0,
    check_registry: bool = True,
) -> Dict[str, float]:
    """
    Extract all registered wearable features for a single 30-second epoch.
    Causal: processes only the signals in epoch_dict.
    """
    bvp = epoch_dict["bvp"]
    acc_x = epoch_dict["acc_x"]
    acc_y = epoch_dict["acc_y"]
    acc_z = epoch_dict["acc_z"]
    eda = epoch_dict["eda"]
    temp = epoch_dict["temp"]

    all_feats: Dict[str, float] = {}

    # Extract sub-modalities
    ppg_feats = extract_ppg_features(bvp, fs=fs)
    acc_feats = extract_acc_features(acc_x, acc_y, acc_z, fs=fs)
    eda_temp_feats = extract_eda_temp_cross_features(eda, temp, bvp, acc_x, acc_y, acc_z, fs=fs)

    all_feats.update(ppg_feats)
    all_feats.update(acc_feats)
    all_feats.update(eda_temp_feats)

    # Sanitize Inf to NaN; preserve genuine NaNs for explicit missingness tracking
    for k, v in all_feats.items():
        if np.isinf(v):
            all_feats[k] = np.nan

    if check_registry:
        registry = get_feature_registry()
        expected = registry.get_feature_names()
        missing = set(expected) - set(all_feats.keys())
        if missing:
            raise KeyError(f"Extractor output missing registered features: {missing}")

    return all_feats
