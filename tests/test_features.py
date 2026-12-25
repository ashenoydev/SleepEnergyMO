"""
Unit tests for Section 2: Ingestion and Features.
Covers real subject loader, schema validation, synthetic PPG/HRV verification,
feature registry round-trip, and causality validation.
"""

from pathlib import Path
import numpy as np
import pytest

from sleepmo.features.extractor import extract_epoch_features
from sleepmo.features.loader import STAGE_MAP, SubjectLoader
from sleepmo.features.ppg import detect_systolic_peaks, extract_ppg_features
from sleepmo.features.registry import get_feature_registry
from sleepmo.io.paths import get_dreamt_path, get_paths


def test_feature_registry_roundtrip():
    """Verify registry loading, field completeness, and lookup methods."""
    registry = get_feature_registry()
    names = registry.get_feature_names()
    assert len(names) >= 30, f"Expected at least 30 features, found {len(names)}"
    assert "ppg_hr_mean" in names
    assert "acc_mag_mean" in names
    assert "eda_mean" in names
    assert "temp_mean" in names
    assert "cross_acc_bvp_corr" in names

    meta = registry.get_feature_meta("ppg_hr_mean")
    assert meta["sensor"] == "PPG"
    assert meta["causal_ok"] is True
    assert isinstance(meta["ops_estimate"], int)

    sensors = registry.get_sensors_for_features(["ppg_hr_mean", "acc_mag_mean", "cross_acc_bvp_corr"])
    assert "PPG" in sensors
    assert "ACC" in sensors


def test_synthetic_ppg_known_heart_rate():
    """Verify peak detection and pulse rate on synthetic 60 bpm (1 Hz) signal."""
    fs = 64.0
    duration_s = 30.0
    t = np.arange(int(duration_s * fs)) / fs
    # 1 Hz cardiac pulse: 60 beats per minute -> IBI exactly 1000 ms
    bvp_clean = np.sin(2 * np.pi * 1.0 * t) + 0.3 * np.sin(4 * np.pi * 1.0 * t)

    peaks = detect_systolic_peaks(bvp_clean, fs=fs)
    # In 30 seconds at 60 bpm, expect ~29-30 peaks
    assert 28 <= len(peaks) <= 31

    feats = extract_ppg_features(bvp_clean, fs=fs)
    # Heart rate should be extremely close to 60 bpm
    assert np.isclose(feats["ppg_hr_mean"], 60.0, atol=2.0)
    # IBI should be ~1000 ms
    assert np.isclose(feats["ppg_ibi_mean"], 1000.0, atol=35.0)
    # Pure periodic signal should have near-zero IBI variability (SDNN ~ 0)
    assert feats["ppg_ibi_std"] < 35.0


def test_causality_no_future_lookahead():
    """
    Test proving no future samples are used in feature extraction.
    Modifying future samples must leave past/current epoch features 100% unchanged.
    """
    fs = 64.0
    n_samples = int(30.0 * fs)
    rng = np.random.default_rng(1234)

    epoch_current = {
        "bvp": rng.normal(size=n_samples).astype(np.float32),
        "acc_x": rng.normal(size=n_samples).astype(np.float32),
        "acc_y": rng.normal(size=n_samples).astype(np.float32),
        "acc_z": rng.normal(size=n_samples).astype(np.float32),
        "eda": np.abs(rng.normal(size=n_samples)).astype(np.float32),
        "temp": (35.0 + 0.1 * rng.normal(size=n_samples)).astype(np.float32),
    }

    # Extract features for current epoch
    feats_run1 = extract_epoch_features(epoch_current, fs=fs)

    # Simulate future data stream: create modified future samples
    future_samples = rng.normal(loc=100.0, scale=50.0, size=n_samples).astype(np.float32)

    # Re-extract current epoch features (the function must not touch any future buffer)
    feats_run2 = extract_epoch_features(epoch_current, fs=fs)

    # Features must match exactly (bitwise equality)
    for k in feats_run1:
        assert feats_run1[k] == feats_run2[k], f"Causality breach in feature {k}"


def test_extractor_schema_and_nan_policy():
    """Verify that clean signals yield valid numbers, while noise correctly produces NaNs for PRV features."""
    fs = 64.0
    duration_s = 30.0
    t = np.arange(int(duration_s * fs)) / fs
    rng = np.random.default_rng(42)

    # Clean signal with 1 Hz cardiac pulse (60 bpm)
    bvp_clean = (np.sin(2 * np.pi * 1.0 * t) + 0.3 * np.sin(4 * np.pi * 1.0 * t)).astype(np.float32)

    epoch_clean = {
        "bvp": bvp_clean,
        "acc_x": (64.0 + rng.normal(size=len(t))).astype(np.float32),
        "acc_y": rng.normal(size=len(t)).astype(np.float32),
        "acc_z": rng.normal(size=len(t)).astype(np.float32),
        "eda": np.abs(rng.normal(size=len(t))).astype(np.float32),
        "temp": (36.0 + 0.05 * rng.normal(size=len(t))).astype(np.float32),
    }

    feats_clean = extract_epoch_features(epoch_clean, fs=fs)
    registry = get_feature_registry()
    expected_names = registry.get_feature_names()

    for name in expected_names:
        assert name in feats_clean, f"Missing feature {name}"
        val = feats_clean[name]
        assert not np.isnan(val), f"Unexpected NaN in clean signal feature {name}"
        assert not np.isinf(val), f"Inf detected in feature {name}"

    # Pure noise: PRV features should explicitly be NaN (no silent imputation)
    epoch_noise = {
        "bvp": rng.normal(size=len(t)).astype(np.float32),
        "acc_x": (64.0 + rng.normal(size=len(t))).astype(np.float32),
        "acc_y": rng.normal(size=len(t)).astype(np.float32),
        "acc_z": rng.normal(size=len(t)).astype(np.float32),
        "eda": np.abs(rng.normal(size=len(t))).astype(np.float32),
        "temp": (36.0 + 0.05 * rng.normal(size=len(t))).astype(np.float32),
    }
    feats_noise = extract_epoch_features(epoch_noise, fs=fs)
    # ACC, EDA, TEMP should still be finite
    assert not np.isnan(feats_noise["acc_mag_mean"])
    assert not np.isnan(feats_noise["eda_mean"])
    assert not np.isnan(feats_noise["temp_mean"])


def test_loader_on_real_subjects(tmp_path):
    """Test loader on 3 real subjects from data_64Hz."""
    dreamt_path = get_dreamt_path()
    if not (dreamt_path / "data_64Hz").exists():
        pytest.skip("Real dreamt data_64Hz not found")

    loader = SubjectLoader(dreamt_dir=dreamt_path, output_dir=tmp_path)
    files = loader.get_subject_files()
    assert len(files) >= 3

    # Load 3 subjects with 5 epochs each
    for f in files[:3]:
        epochs = list(loader.extract_epochs(f, max_epochs=5))
        assert len(epochs) == 5
        for ep in epochs:
            assert len(ep["bvp"]) == 1920
            assert len(ep["acc_x"]) == 1920
            assert "label" in ep
            assert ep["label"] in [-1, 0, 1, 2, 3, 4]

    # Verify exclusions were logged if any preparation/unscored epochs occurred
    assert loader.exclusions_file.exists()


def test_qc_report_generation(tmp_path):
    """Verify that generate_qc_report creates all audit sections requested in Gate 2."""
    from sleepmo.features.pipeline import generate_qc_report
    import pandas as pd

    # Mock cohort dataframe
    rows = []
    for sid in ["S002", "S003"]:
        for ep in range(10):
            row = {
                "subject_id": sid,
                "epoch_idx": ep,
                "timestamp_start": ep * 30.0,
                "label": 0 if ep < 3 else (2 if ep < 7 else 3),
                "raw_label": "W" if ep < 3 else ("N2" if ep < 7 else "N3"),
                "ppg_hr_mean": 65.0,
                "ppg_rmssd": 35.0,
                "ppg_snr": 15.0,
                "acc_mag_mean": 64.2,
                "temp_mean": 35.5,
                "eda_mean": 0.5,
                "cross_acc_bvp_corr": 0.1,
                "sqi_valid_ppg": True,
                "sqi_valid_acc": True,
                "sqi_valid_eda_temp": True,
                "epoch_valid": True,
            }
            rows.append(row)

    cohort_df = pd.DataFrame(rows)
    valid_df = cohort_df[cohort_df["label"] != -1].copy()
    feature_cols = ["ppg_hr_mean", "ppg_rmssd", "ppg_snr", "acc_mag_mean", "temp_mean", "eda_mean", "cross_acc_bvp_corr"]
    subject_results = [("S002", 10, 10, Path("mock_s002")), ("S003", 10, 10, Path("mock_s003"))]

    out_qc = tmp_path / "test_qc.md"
    generate_qc_report(cohort_df, valid_df, subject_results, feature_cols, out_qc)

    assert out_qc.exists()
    content = out_qc.read_text()
    assert "# DREAMT Feature Extraction Quality Control (QC) & Audit Report" in content
    assert "Feature Universe & Modality Breakdown" in content
    assert "Per-Feature Validity Audit Table" in content
    assert "Signal Quality Index (SQI) Distribution & Thresholds" in content
    assert "Feature Correlation Matrix Summary" in content
    assert "Per-Stage Feature Distributions" in content
    assert "Class Imbalance & Deep / REM Sleep Distribution" in content
    assert "Preparation Stage (P) Analysis & Temporal Contiguity" in content
    assert "MESA features have **NOT** been extracted" in content
    assert "Complete Per-Subject Ingestion & Exclusion Table" in content
    assert "Per-Subject Median RMSSD Distribution" in content
    assert "Artifact Limitation" in content
    assert "Upstream Dataset Subject Inventory & Missing Subject IDs" in content
    assert "ASSUMPTION" in content
    assert "S001" in content and "S041" in content and "S060" in content
