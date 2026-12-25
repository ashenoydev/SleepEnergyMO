"""
Accelerometer feature extraction: motion magnitude, actigraphy counts, posture tilt, and spectral entropy.
Strictly causal: computed on epoch window samples without lookahead.
"""

from typing import Dict
import numpy as np
from scipy import signal


def extract_acc_features(
    acc_x: np.ndarray, acc_y: np.ndarray, acc_z: np.ndarray, fs: float = 64.0
) -> Dict[str, float]:
    """Extract 12 accelerometer motion and posture features."""
    feats: Dict[str, float] = {}

    # Vector magnitude
    mag = np.sqrt(acc_x**2 + acc_y**2 + acc_z**2)
    feats["acc_mag_mean"] = float(np.mean(mag))
    feats["acc_mag_std"] = float(np.std(mag))
    feats["acc_mag_max"] = float(np.max(mag))
    feats["acc_mag_mad"] = float(np.median(np.abs(mag - np.median(mag))))

    # Euclidean Norm Minus One (ENMO) - metric of dynamic physical acceleration
    # DREAMT E4 accelerometer unit is 1/64g, so 1g is ~64 units.
    g_baseline = 64.0
    enmo = np.maximum(0.0, mag - g_baseline)
    feats["acc_enmo_mean"] = float(np.mean(enmo))

    # Activity count: dynamic acceleration exceeding movement threshold
    thresh = 5.0
    feats["acc_activity_count"] = float(np.sum(enmo > thresh))

    # Zero crossings of mean-centered magnitude
    mag_centered = mag - np.mean(mag)
    zero_crosses = np.sum(np.diff(mag_centered > 0) != 0)
    feats["acc_zero_crossings"] = float(zero_crosses / max(1, len(mag)))

    # Posture angles: Pitch and Roll in degrees
    # Pitch: atan2(x, sqrt(y^2 + z^2))
    pitch = np.degrees(np.arctan2(acc_x, np.sqrt(acc_y**2 + acc_z**2) + 1e-6))
    # Roll: atan2(y, z)
    roll = np.degrees(np.arctan2(acc_y, acc_z + 1e-6))

    feats["acc_pitch_mean"] = float(np.mean(pitch))
    feats["acc_roll_mean"] = float(np.mean(roll))

    # Posture changes: count of angle shifts > 15 degrees in rolling 1-second chunks
    step = int(fs)
    pitch_blocks = [np.mean(pitch[i:i + step]) for i in range(0, len(pitch) - step + 1, step)]
    roll_blocks = [np.mean(roll[i:i + step]) for i in range(0, len(roll) - step + 1, step)]
    if len(pitch_blocks) > 1:
        d_pitch = np.abs(np.diff(pitch_blocks))
        d_roll = np.abs(np.diff(roll_blocks))
        feats["acc_posture_changes"] = float(np.sum((d_pitch > 15.0) | (d_roll > 15.0)))
    else:
        feats["acc_posture_changes"] = 0.0

    # Spectral features: dominant frequency and spectral entropy of movement
    freqs, psd = signal.welch(mag_centered, fs=fs, nperseg=min(len(mag_centered), 256))
    if len(freqs) > 1 and np.sum(psd) > 0:
        feats["acc_dominant_freq"] = float(freqs[np.argmax(psd)])
        psd_norm = psd / np.sum(psd)
        psd_norm = psd_norm[psd_norm > 0]
        entropy = -np.sum(psd_norm * np.log2(psd_norm))
        max_entropy = np.log2(len(psd_norm)) if len(psd_norm) > 1 else 1.0
        feats["acc_spectral_entropy"] = float(entropy / max_entropy) if max_entropy > 0 else 0.0
    else:
        feats["acc_dominant_freq"] = 0.0
        feats["acc_spectral_entropy"] = 0.0

    return feats
