"""Unit tests for dataset inspection and integrity audit on synthetic mock data."""
import sys
from pathlib import Path
import pytest

# Ensure scripts directory is accessible
SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from inspect_dataset import (
    create_synthetic_mock_dataset,
    scan_directory_tree,
    verify_sha256sums,
    run_inspection,
)


def test_synthetic_mock_creation_and_scan(tmp_path):
    mock_root = tmp_path / "mock_dreamt"
    create_synthetic_mock_dataset(mock_root)

    tree = scan_directory_tree(mock_root)
    assert tree["total_files"] > 0
    assert "data_64Hz" in tree["subdirs"]
    assert "empty_folder" in tree["subdirs"]
    assert tree["subdirs"]["empty_folder"]["is_empty"] is True
    assert tree["subdirs"]["empty_folder"]["count"] == 0
    assert tree["subdirs"]["data_64Hz"]["is_empty"] is False


def test_checksum_verification_detects_mismatch_and_missing(tmp_path):
    mock_root = tmp_path / "mock_dreamt"
    create_synthetic_mock_dataset(mock_root)

    chk_file = mock_root / "SHA256SUMS.txt"
    results = verify_sha256sums(mock_root, chk_file)

    assert len(results["matches"]) == 1  # Metadata.txt
    assert len(results["mismatches"]) == 1  # S001_whole_df.csv has intentional dummy hash
    assert len(results["missing"]) == 1  # nonexistent.csv
    assert results["mismatches"][0]["file"] == "data_64Hz/S001_whole_df.csv"
    assert results["missing"][0] == "data_64Hz/nonexistent.csv"


def test_run_inspection_test_mode(tmp_path):
    report_file = tmp_path / "test_inspection_report.md"
    run_inspection(test_mode=True, output_report_path=report_file)

    assert report_file.exists()
    content = report_file.read_text()
    assert "# DREAMT Dataset Inspection & Integrity Report" in content
    assert "empty_folder" in content
    assert "EMPTY (Not Usable)" in content
    assert "Mismatches Detected" in content
    assert "Missing Files" in content
    assert "data_64Hz/S001_whole_df.csv" in content
    assert "data_64Hz/nonexistent.csv" in content
