"""
PPG / BVP causal feature extraction: peak detection, pulse rate variability, SQI, morphology.
Strictly causal: uses forward-only IIR filtering (lfilter) and epoch-local past samples only.
"""

from typing import Dict, List, Tuple
import numpy as np
from scipy import signal
from scipy.stats import skew, kurtosis


def causal_bandpass_bvp(bvp: np.ndarray, fs: float = 64.0, lowcut: float = 0.5, highcut: float = 5.0) -> np.ndarray:
    """Strictly causal 2nd order Butterworth bandpass filter."""
    nyq = 0.5 * fs
    low = max(0.01, lowcut / nyq)
    high = min(0.99, highcut / nyq)
    b, a = signal.butter(2, [low, high], btype="bandpass")
    return signal.lfilter(b, a, bvp)


def detect_systolic_peaks(filtered_bvp: np.ndarray, fs: float = 64.0) -> np.ndarray:
    """Detect systolic peaks with causal adaptive refractory thresholding."""
    min_distance = int(0.35 * fs)  # ~170 bpm max
    # Local peak threshold based on signal envelope
    peaks, _ = signal.find_peaks(filtered_bvp, distance=min_distance)
    if len(peaks) > 2:
        threshold = np.mean(filtered_bvp[peaks]) * 0.2
        peaks = peaks[filtered_bvp[peaks] > threshold]
    return peaks


def clean_interbeat_intervals(raw_ibis: np.ndarray) -> Tuple[np.ndarray, float]:
    """
    Apply physiological validity bounds to inter-beat intervals.
    - Valid human range during sleep: 300 ms (200 bpm) to 2000 ms (30 bpm).
    - Successive jump rejection: > 50% deviation from local median.
    Returns (cleaned_ibis, fraction_removed).
    """
    if len(raw_ibis) == 0:
        return raw_ibis, 0.0

    total_raw = len(raw_ibis)
    valid_range = (raw_ibis >= 300.0) & (raw_ibis <= 2000.0)
    cleaned = raw_ibis[valid_range]

    if len(cleaned) > 2:
        med = float(np.median(cleaned))
        if med > 0:
            valid_jump = np.abs(cleaned - med) <= (0.50 * med)
            cleaned = cleaned[valid_jump]

    removed_count = total_raw - len(cleaned)
    fraction_removed = float(removed_count / total_raw)
    return cleaned, fraction_removed


def compute_sample_entropy(data: np.ndarray, m: int = 2, r_factor: float = 0.2) -> float:
    """Compute Sample Entropy for a 1D sequence."""
    N = len(data)
    if N < 5:
        return np.nan
    r = r_factor * np.std(data)
    if r == 0:
        return np.nan

    def _matches(dim: int) -> int:
        count = 0
        patterns = np.array([data[i:i + dim] for i in range(N - dim)])
        if len(patterns) < 2:
            return 1
        for i in range(len(patterns)):
            diff = np.max(np.abs(patterns[i + 1:] - patterns[i]), axis=1)
            count += np.sum(diff <= r)
        return max(1, count)

    A = _matches(m + 1)
    B = _matches(m)
    return float(-np.log(A / B)) if B > 0 else np.nan


def extract_ppg_features(bvp: np.ndarray, fs: float = 64.0) -> Dict[str, float]:
    """Extract all 20 PPG features from raw BVP signal in a strictly causal manner."""
    feats: Dict[str, float] = {}

    filtered = causal_bandpass_bvp(bvp, fs=fs)
    peaks = detect_systolic_peaks(filtered, fs=fs)

    # SQI features directly from filtered waveform
    feats["ppg_skewness"] = float(skew(filtered))
    feats["ppg_kurtosis"] = float(kurtosis(filtered))

    # Signal-to-noise ratio: power in cardiac band (0.5-3.5 Hz) vs noise (>4.0 Hz)
    freqs, psd = signal.welch(filtered, fs=fs, nperseg=min(len(filtered), 256))
    cardiac_mask = (freqs >= 0.5) & (freqs <= 3.5)
    noise_mask = freqs > 4.0
    cardiac_power = np.sum(psd[cardiac_mask])
    noise_power = np.sum(psd[noise_mask])
    feats["ppg_snr"] = float(10.0 * np.log10(cardiac_power / (noise_power + 1e-8))) if noise_power > 0 else 20.0

    raw_ibis = (np.diff(peaks) / fs) * 1000.0  # ms
    cleaned_ibis, frac_removed = clean_interbeat_intervals(raw_ibis)
    feats["ppg_ibi_removed_fraction"] = frac_removed

    # Fallback to NaN if low SNR (< 0 dB) or not enough valid peaks/IBIs detected
    if feats["ppg_snr"] < 0.0 or len(cleaned_ibis) < 3:
        default_keys = [
            "ppg_hr_mean", "ppg_hr_std", "ppg_ibi_mean", "ppg_ibi_std",
            "ppg_rmssd", "ppg_pnn50", "ppg_vlf_power", "ppg_lf_power",
            "ppg_hf_power", "ppg_lf_hf_ratio", "ppg_sd1", "ppg_sd2",
            "ppg_sd_ratio", "ppg_sample_entropy", "ppg_perfusion_index",
            "ppg_amplitude_mean", "ppg_amplitude_std"
        ]
        for k in default_keys:
            feats[k] = np.nan
        return feats

    # Heart rate from cleaned IBIs
    hr_inst = 60000.0 / np.clip(cleaned_ibis, 300.0, 2000.0)

    feats["ppg_hr_mean"] = float(np.mean(hr_inst))
    feats["ppg_hr_std"] = float(np.std(hr_inst))
    feats["ppg_ibi_mean"] = float(np.mean(cleaned_ibis))
    feats["ppg_ibi_std"] = float(np.std(cleaned_ibis))

    # Successive differences
    succ_diffs = np.diff(cleaned_ibis)
    feats["ppg_rmssd"] = float(np.sqrt(np.mean(succ_diffs**2))) if len(succ_diffs) > 0 else np.nan
    feats["ppg_pnn50"] = float(100.0 * np.sum(np.abs(succ_diffs) > 50.0) / len(succ_diffs)) if len(succ_diffs) > 0 else np.nan

    # Poincare SD1, SD2
    if len(succ_diffs) > 1:
        sd1 = np.sqrt(0.5 * np.var(succ_diffs, ddof=1))
        sd2_sq = 2.0 * np.var(cleaned_ibis, ddof=1) - 0.5 * np.var(succ_diffs, ddof=1)
        sd2 = np.sqrt(max(0.0, sd2_sq))
        feats["ppg_sd1"] = float(sd1)
        feats["ppg_sd2"] = float(sd2)
        feats["ppg_sd_ratio"] = float(sd1 / (sd2 + 1e-8))
    else:
        feats["ppg_sd1"] = np.nan
        feats["ppg_sd2"] = np.nan
        feats["ppg_sd_ratio"] = np.nan

    # Sample entropy
    feats["ppg_sample_entropy"] = compute_sample_entropy(cleaned_ibis)

    # Frequency domain PRV
    # Resample cleaned IBI to uniform 4 Hz grid
    t_clean = np.cumsum(cleaned_ibis) / 1000.0
    if len(t_clean) > 3 and (t_clean[-1] - t_clean[0]) > 2.0:
        t_uniform = np.arange(t_clean[0], t_clean[-1], 0.25)
        if len(t_uniform) > 8:
            ibi_interp = np.interp(t_uniform, t_clean, cleaned_ibis)
            f_ibi, p_ibi = signal.welch(ibi_interp - np.mean(ibi_interp), fs=4.0, nperseg=min(len(t_uniform), 64))
            vlf_mask = (f_ibi >= 0.01) & (f_ibi < 0.04)
            lf_mask = (f_ibi >= 0.04) & (f_ibi < 0.15)
            hf_mask = (f_ibi >= 0.15) & (f_ibi <= 0.40)

            vlf_p = float(np.sum(p_ibi[vlf_mask]))
            lf_p = float(np.sum(p_ibi[lf_mask]))
            hf_p = float(np.sum(p_ibi[hf_mask]))

            feats["ppg_vlf_power"] = vlf_p
            feats["ppg_lf_power"] = lf_p
            feats["ppg_hf_power"] = hf_p
            feats["ppg_lf_hf_ratio"] = float(lf_p / (hf_p + 1e-8))
        else:
            feats["ppg_vlf_power"] = np.nan
            feats["ppg_lf_power"] = np.nan
            feats["ppg_hf_power"] = np.nan
            feats["ppg_lf_hf_ratio"] = np.nan
    else:
        feats["ppg_vlf_power"] = np.nan
        feats["ppg_lf_power"] = np.nan
        feats["ppg_hf_power"] = np.nan
        feats["ppg_lf_hf_ratio"] = np.nan

    # Pulse amplitudes and perfusion index
    min_distance = int(0.35 * fs)
    troughs, _ = signal.find_peaks(-filtered, distance=min_distance)
    if len(troughs) > 1 and len(peaks) > 1:
        amps = np.abs(filtered[peaks[:min(len(peaks), len(troughs))]] - filtered[troughs[:min(len(peaks), len(troughs))]])
        feats["ppg_amplitude_mean"] = float(np.mean(amps))
        feats["ppg_amplitude_std"] = float(np.std(amps))
        dc = np.abs(np.mean(bvp)) + 1e-6
        feats["ppg_perfusion_index"] = float(np.mean(amps) / dc)
    else:
        feats["ppg_amplitude_mean"] = np.nan
        feats["ppg_amplitude_std"] = np.nan
        feats["ppg_perfusion_index"] = np.nan

    return feats
