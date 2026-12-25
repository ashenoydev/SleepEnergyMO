"""Tests for atomic file writing utilities."""
import os
import json
import pytest
import torch
from pathlib import Path
from sleepmo.io.atomic import atomic_write, atomic_write_json, atomic_save_torch, atomic_open


def test_atomic_write_basic(tmp_path):
    target = tmp_path / "test.txt"
    atomic_write(target, "hello world", scratch_dir=tmp_path)
    assert target.exists()
    assert target.read_text() == "hello world"


def test_atomic_write_bytes(tmp_path):
    target = tmp_path / "test.bin"
    data = b"\x00\x01\x02\x03\x04"
    atomic_write(target, data, scratch_dir=tmp_path)
    assert target.read_bytes() == data


def test_atomic_write_json(tmp_path):
    target = tmp_path / "data.json"
    obj = {"metric": "kappa", "value": 0.85, "folds": [1, 2, 3]}
    atomic_write_json(target, obj, scratch_dir=tmp_path)
    with open(target, "r") as f:
        loaded = json.load(f)
    assert loaded == obj


def test_atomic_save_torch(tmp_path):
    target = tmp_path / "weights.pt"
    tensors = {"w": torch.tensor([1.0, 2.0]), "b": torch.tensor([0.5])}
    atomic_save_torch(target, tensors, scratch_dir=tmp_path)
    loaded = torch.load(target, weights_only=True)
    assert torch.equal(loaded["w"], tensors["w"])
    assert torch.equal(loaded["b"], tensors["b"])


def test_atomic_write_interrupted_leaves_target_intact(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("original content")

    # Simulate an error/interruption during atomic open
    with pytest.raises(RuntimeError, match="simulated failure"):
        with atomic_open(target, "w", scratch_dir=tmp_path) as f:
            f.write("partial new content")
            raise RuntimeError("simulated failure")

    # Original content must be untouched
    assert target.read_text() == "original content"
    # No temporary files should linger in the directory
    leftover_tmp = [p for p in tmp_path.glob("*.tmp*")]
    assert len(leftover_tmp) == 0
