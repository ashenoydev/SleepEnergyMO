"""Tests for path management and validation."""
import pytest
from pathlib import Path
from sleepmo.io.paths import validate_paths, ProjectPaths


def test_valid_paths(tmp_path):
    data_dir = tmp_path / "Heavy_Data" / "SleepEnergyMO"
    output_dir = tmp_path / "Light_Outputs" / "SleepEnergyMO"
    scratch_dir = tmp_path / "scratch" / "SleepEnergyMO"

    data_dir.mkdir(parents=True)
    (data_dir / "dreamt").mkdir()

    paths = validate_paths(data_dir, output_dir, scratch_dir, require_dreamt=True)
    assert isinstance(paths, ProjectPaths)
    assert paths.data_dir == data_dir
    assert paths.output_dir == output_dir
    assert paths.scratch_dir == scratch_dir
    assert paths.checkpoints.exists()
    assert paths.logs.exists()


def test_non_distinct_paths(tmp_path):
    d = tmp_path / "shared"
    d.mkdir()
    with pytest.raises(ValueError, match="three distinct"):
        validate_paths(d, d, tmp_path / "scratch", require_dreamt=False)


def test_scratch_under_syncthing(tmp_path):
    data_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    scratch_dir = tmp_path / "Syncthing" / "scratch"
    data_dir.mkdir()

    with pytest.raises(ValueError, match="must NOT be under a Syncthing root"):
        validate_paths(data_dir, output_dir, scratch_dir, require_dreamt=False)


def test_data_dir_inside_code(tmp_path):
    data_dir = tmp_path / "Code" / "Heavy_Data"
    output_dir = tmp_path / "output"
    scratch_dir = tmp_path / "scratch"
    data_dir.mkdir(parents=True)

    with pytest.raises(ValueError, match="must not be inside the Code"):
        validate_paths(data_dir, output_dir, scratch_dir, require_dreamt=False)


def test_missing_data_dir(tmp_path):
    data_dir = tmp_path / "nonexistent"
    output_dir = tmp_path / "output"
    scratch_dir = tmp_path / "scratch"

    with pytest.raises(FileNotFoundError, match="does not exist"):
        validate_paths(data_dir, output_dir, scratch_dir, require_dreamt=False)


def test_missing_dreamt_dir(tmp_path):
    data_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    scratch_dir = tmp_path / "scratch"
    data_dir.mkdir()

    with pytest.raises(FileNotFoundError, match="contain a 'dreamt' subdirectory"):
        validate_paths(data_dir, output_dir, scratch_dir, require_dreamt=True)
