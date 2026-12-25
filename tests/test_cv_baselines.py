"""
Unit and integration tests for Section 3: CV, Leakage Guards, Metrics, and Baselines.
Verifies that leaky splits strictly raise LeakageError, night metrics calculate correctly,
and baselines execute cleanly in test-mode.
"""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from sleepmo.baselines.pipeline import run_baselines_pipeline
from sleepmo.cv.guards import LeakageError, assert_no_row_overlap, assert_no_subject_overlap
from sleepmo.cv.split import get_outer_folds, map_labels_to_task
from sleepmo.models.metrics import (
    compute_classification_metrics,
    compute_single_night_parameters,
    evaluate_cohort_night_metrics,
)


def test_leakage_guards_raise():
    """Verify that any subject or row overlap strictly raises LeakageError."""
    # Subject overlap
    with pytest.raises(LeakageError, match="CRITICAL LEAKAGE DETECTED"):
        assert_no_subject_overlap({"S002", "S003", "S004"}, {"S004", "S005"})

    # Valid subject isolation should pass without error
    assert_no_subject_overlap({"S002", "S003"}, {"S004", "S005"})

    # Row index overlap
    with pytest.raises(LeakageError, match="rows overlap"):
        assert_no_row_overlap([0, 1, 2, 3], [3, 4, 5])

    # Valid row isolation
    assert_no_row_overlap([0, 1, 2], [3, 4, 5])


def test_3class_task_mapping():
    """Verify primary 3-class mapping: 0->0 (Wake), 1/2/3->1 (NREM), 4->2 (REM)."""
    raw_labels = np.array([0, 1, 2, 3, 4, 0, 2])
    mapped = map_labels_to_task(raw_labels, task="3class")
    expected = np.array([0, 1, 1, 1, 2, 0, 1])
    assert np.array_equal(mapped, expected)


def test_outer_folds_subject_isolation():
    """Verify that get_outer_folds generates folds with zero subject overlap."""
    rows = []
    for sid in [f"S{i:03d}" for i in range(2, 12)]:
        for ep in range(10):
            rows.append({
                "subject_id": sid,
                "label": ep % 5,
                "epoch_idx": ep,
            })
    mock_df = pd.DataFrame(rows)

    folds = get_outer_folds(mock_df, n_folds=3, seed=42, task="3class")
    assert len(folds) == 3

    for train_idx, test_idx in folds:
        train_subjs = set(mock_df.iloc[train_idx]["subject_id"].unique())
        test_subjs = set(mock_df.iloc[test_idx]["subject_id"].unique())
        assert len(train_subjs.intersection(test_subjs)) == 0


def test_night_parameters_calculation():
    """Verify TST, SE, SOL, and WASO calculation on known mock sequence."""
    # Sequence: 2 Wake (1.0 min SOL), 4 Sleep, 2 Wake (WASO 1.0 min), 2 Sleep
    # Total epochs = 10 (5.0 min TIB)
    # Sleep epochs = 6 (3.0 min TST)
    # SE = 100 * 3.0 / 5.0 = 60.0%
    # SOL = 2 * 0.5 = 1.0 min
    # WASO = 2 * 0.5 = 1.0 min
    labels = np.array([0, 0, 1, 1, 1, 1, 0, 0, 2, 2])
    res = compute_single_night_parameters(labels, epoch_duration_min=0.5)

    assert np.isclose(res["TST"], 3.0)
    assert np.isclose(res["SE"], 60.0)
    assert np.isclose(res["SOL"], 1.0)
    assert np.isclose(res["WASO"], 1.0)


def test_baselines_pipeline_test_mode(tmp_path):
    """Test running baselines pipeline in test mode on real valid parquet file."""
    res = run_baselines_pipeline(test_mode=True, task="3class", max_subjects=3)
    assert "aggregated" in res
    assert "full_set" in res["aggregated"]
    assert "majority_class" in res["aggregated"]
    assert "acc_only" in res["aggregated"]
    assert "ppg_only" in res["aggregated"]

    # Verify metrics are finite and bounded
    full_kappa = res["aggregated"]["full_set"]["kappa_mean"]
    assert -1.0 <= full_kappa <= 1.0
    full_e = res["aggregated"]["full_set"]["energy_mean"]
    assert full_e > 0.0

    # Verify output report exists
    report_path = Path(res["report_path"])
    assert report_path.exists()
    content = report_path.read_text()
    assert "Baseline Performance Evaluation Report" in content
    assert "Summary Performance Across Methods" in content
