"""
EDA, Skin Temperature, and Cross-Modal feature extraction.
Strictly causal: computed on epoch window samples without lookahead.
"""

from typing import Dict
import numpy as np
from scipy import signal


def extract_eda_temp_cross_features(
    eda: np.ndarray,
    temp: np.ndarray,
    bvp: np.ndarray,
    acc_x: np.ndarray,
    acc_y: np.ndarray,
    acc_z: np.ndarray,
    fs: float = 64.0,
) -> Dict[str, float]:
    """Extract EDA, TEMP, and cross-sensor features."""
    feats: Dict[str, float] = {}

    # 1. EDA Features
    feats["eda_mean"] = float(np.mean(eda))
    feats["eda_std"] = float(np.std(eda))

    # EDA linear drift / slope
    t = np.arange(len(eda)) / fs
    if len(eda) > 2 and np.std(t) > 0:
        p_eda = np.polyfit(t, eda, 1)
        feats["eda_slope"] = float(p_eda[0])
    else:
        feats["eda_slope"] = 0.0

    # Phasic Skin Conductance Response (SCR) peaks
    # High-pass filter EDA above 0.05 Hz to isolate phasic component
    nyq = 0.5 * fs
    b, a = signal.butter(1, 0.05 / nyq, btype="highpass")
    eda_phasic = signal.lfilter(b, a, eda)
    scr_peaks, _ = signal.find_peaks(eda_phasic, height=0.01, distance=int(1.0 * fs))
    feats["eda_scr_peaks"] = float(len(scr_peaks))

    # 2. Skin Temperature Features
    feats["temp_mean"] = float(np.mean(temp))
    feats["temp_std"] = float(np.std(temp))

    if len(temp) > 2 and np.std(t) > 0:
        p_temp = np.polyfit(t, temp, 1)
        feats["temp_slope"] = float(p_temp[0])
    else:
        feats["temp_slope"] = 0.0

    # 3. Cross-modal: ACC-BVP Motion Artifact Correlation
    # Correlation between ACC magnitude envelope and BVP envelope
    acc_mag = np.sqrt(acc_x**2 + acc_y**2 + acc_z**2)
    bvp_rect = np.abs(bvp - np.mean(bvp))

    # Downsample / block average to 4 Hz
    block = max(1, int(fs / 4.0))
    acc_down = [np.mean(acc_mag[i:i + block]) for i in range(0, len(acc_mag) - block + 1, block)]
    bvp_down = [np.mean(bvp_rect[i:i + block]) for i in range(0, len(bvp_rect) - block + 1, block)]

    if len(acc_down) > 4 and np.std(acc_down) > 1e-6 and np.std(bvp_down) > 1e-6:
        r = np.corrcoef(acc_down, bvp_down)[0, 1]
        feats["cross_acc_bvp_corr"] = float(0.0 if np.isnan(r) else r)
    else:
        feats["cross_acc_bvp_corr"] = 0.0

    return feats
