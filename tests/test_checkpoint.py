"""Tests for CheckpointManager, rotation, corruption fallback, and config guard."""
import time
import pytest
import torch
from pathlib import Path
from sleepmo.io.checkpoint import (
    CheckpointManager,
    ConfigHashMismatchError,
    compute_config_hash,
    mark_success,
    check_success,
)


def test_config_hash_consistency():
    cfg1 = {"b": 2, "a": 1, "nested": {"y": 20, "x": 10}}
    cfg2 = {"nested": {"x": 10, "y": 20}, "a": 1, "b": 2}
    assert compute_config_hash(cfg1) == compute_config_hash(cfg2)


def test_checkpoint_rotation_and_recovery(tmp_path):
    mgr = CheckpointManager(name="test_model", scratch_dir=tmp_path, keep=2)
    h = "test_hash"

    state0 = {"step": 0, "config_hash": h}
    mgr.save(state0, metadata={"config_hash": h})
    time.sleep(0.01)

    state1 = {"step": 1, "config_hash": h}
    mgr.save(state1, metadata={"config_hash": h})
    time.sleep(0.01)

    # Load should retrieve latest (state1)
    loaded, meta = mgr.load(config_hash=h)
    assert loaded["step"] == 1

    # Save state2 (should overwrite slot 0)
    state2 = {"step": 2, "config_hash": h}
    mgr.save(state2, metadata={"config_hash": h})

    loaded, meta = mgr.load(config_hash=h)
    assert loaded["step"] == 2


def test_checkpoint_corruption_fallback(tmp_path):
    mgr = CheckpointManager(name="robust_model", scratch_dir=tmp_path, keep=2)
    h = "hash123"

    # Save state 0
    state0 = {"step": 0, "val": 42, "config_hash": h}
    mgr.save(state0, metadata={"config_hash": h})
    time.sleep(0.02)

    # Save state 1 (latest)
    state1 = {"step": 1, "val": 99, "config_hash": h}
    mgr.save(state1, metadata={"config_hash": h})

    # Verify latest loads properly
    loaded, _ = mgr.load(config_hash=h)
    assert loaded["step"] == 1

    # Corrupt the latest checkpoint file
    latest_file = mgr.latest_path()
    assert latest_file is not None
    latest_file.write_bytes(b"CORRUPTED_GARBAGE_NOT_A_PICKLE")

    # Load should automatically fall back to state 0!
    fallback_loaded, _ = mgr.load(config_hash=h)
    assert fallback_loaded is not None
    assert fallback_loaded["step"] == 0
    assert fallback_loaded["val"] == 42


def test_config_hash_mismatch_guard(tmp_path):
    mgr = CheckpointManager(name="guard_model", scratch_dir=tmp_path, keep=2)
    h1 = "hash_v1"
    h2 = "hash_v2"

    state = {"epoch": 5, "config_hash": h1}
    mgr.save(state, metadata={"config_hash": h1})

    # Loading with correct hash works
    loaded, _ = mgr.load(config_hash=h1)
    assert loaded["epoch"] == 5

    # Loading with mismatched hash raises ConfigHashMismatchError
    with pytest.raises(ConfigHashMismatchError, match="Config hash mismatch"):
        mgr.load(config_hash=h2)

    # Loading with force_restart=True bypasses and returns None
    assert mgr.load(config_hash=h2, force_restart=True) is None


def test_stage_success_markers(tmp_path):
    h = "stage_hash"
    assert not check_success("inspect", h, tmp_path)

    mark_success("inspect", h, tmp_path, git_hash="abc1234")
    assert check_success("inspect", h, tmp_path)
    assert not check_success("inspect", "different_hash", tmp_path)
    assert not check_success("features", h, tmp_path)
