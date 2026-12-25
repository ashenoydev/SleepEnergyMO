"""Checkpoint management, rotation, corruption fallback, and stage completion markers."""
import json
import hashlib
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import torch

from .atomic import atomic_write_json, atomic_save_torch


class ConfigHashMismatchError(Exception):
    """Raised when an existing checkpoint matches a different configuration hash."""
    pass


def compute_config_hash(config_dict: Dict[str, Any]) -> str:
    """Compute SHA-256 hash of canonical JSON representation of configuration dictionary."""
    json_str = json.dumps(config_dict, sort_keys=True)
    return hashlib.sha256(json_str.encode('utf-8')).hexdigest()


class CheckpointManager:
    """
    Manages rotating checkpoints with atomic writes and fallback on corruption.
    Default keep=2 retains the current and immediately preceding checkpoint.
    """

    def __init__(
        self,
        name: Union[str, Path] = "checkpoint",
        scratch_dir: Optional[Union[str, Path]] = None,
        keep: int = 2,
    ):
        if scratch_dir is None:
            # If only one argument was passed and it's a directory
            p = Path(name)
            self.scratch_dir = p
            self.name = "checkpoint"
        else:
            self.name = str(name)
            self.scratch_dir = Path(scratch_dir)

        self.keep = max(2, keep)
        self.scratch_dir.mkdir(parents=True, exist_ok=True)
        self.current_slot = self._detect_initial_slot()

    def _get_path(self, slot: int) -> Path:
        return self.scratch_dir / f"{self.name}_slot_{slot}.pt"

    def _get_meta_path(self, slot: int) -> Path:
        return self.scratch_dir / f"{self.name}_slot_{slot}_meta.json"

    def _detect_initial_slot(self) -> int:
        """Find the next slot index based on existing files."""
        max_slot = 0
        for i in range(self.keep):
            p = self._get_path(i)
            if p.exists():
                max_slot = max(max_slot, i + 1)
        return max_slot

    def save(
        self,
        state_dict: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None,
        name: Optional[str] = None,
    ) -> Path:
        """Atomically save checkpoint and metadata to rotating slot."""
        if name:
            self.name = name

        if metadata is None:
            metadata = {}

        if "config_hash" in state_dict and "config_hash" not in metadata:
            metadata["config_hash"] = state_dict["config_hash"]

        metadata["timestamp"] = time.time()
        slot = self.current_slot % self.keep
        ckpt_path = self._get_path(slot)
        meta_path = self._get_meta_path(slot)

        atomic_save_torch(ckpt_path, state_dict, scratch_dir=self.scratch_dir)
        atomic_write_json(meta_path, metadata, scratch_dir=self.scratch_dir)

        self.current_slot += 1
        return ckpt_path

    def exists(self) -> bool:
        """Check if any valid checkpoint exists."""
        return any(self._get_path(i).exists() for i in range(self.keep))

    def get_slots_by_recency(self) -> List[Tuple[float, int, Path, Path]]:
        """Return list of existing slots sorted from newest to oldest by modification time."""
        slots = []
        for i in range(self.keep):
            p = self._get_path(i)
            if p.exists():
                meta_p = self._get_meta_path(i)
                slots.append((p.stat().st_mtime, i, p, meta_p))
        slots.sort(key=lambda x: x[0], reverse=True)
        return slots

    def latest_path(self) -> Optional[Path]:
        """Return path to the most recent checkpoint file, or None."""
        slots = self.get_slots_by_recency()
        return slots[0][2] if slots else None

    def load(
        self,
        config_hash: Optional[str] = None,
        force_restart: bool = False,
        name: Optional[str] = None,
    ) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
        """
        Load latest checkpoint. If corrupted, fall back to previous checkpoint.
        If config_hash does not match, raise ConfigHashMismatchError.
        """
        if force_restart:
            return None

        if name:
            self.name = name

        slots = self.get_slots_by_recency()
        if not slots:
            return None

        for mtime, slot_idx, ckpt_path, meta_path in slots:
            metadata: Dict[str, Any] = {}
            if meta_path.exists():
                try:
                    with open(meta_path, "r") as f:
                        metadata = json.load(f)
                except Exception:
                    metadata = {}

            # Check config hash guard from metadata if available
            if config_hash is not None and "config_hash" in metadata:
                if metadata["config_hash"] != config_hash:
                    raise ConfigHashMismatchError(
                        f"Config hash mismatch in checkpoint {ckpt_path.name}: "
                        f"expected {config_hash}, found {metadata['config_hash']}"
                    )

            try:
                state_dict = torch.load(ckpt_path, map_location="cpu", weights_only=False)

                # Check config hash inside state_dict if not in metadata
                if config_hash is not None and "config_hash" in state_dict:
                    if state_dict["config_hash"] != config_hash:
                        raise ConfigHashMismatchError(
                            f"Config hash mismatch inside state_dict of {ckpt_path.name}: "
                            f"expected {config_hash}, found {state_dict['config_hash']}"
                        )

                return state_dict, metadata
            except ConfigHashMismatchError:
                raise
            except Exception as e:
                # Corrupt checkpoint, attempt fallback
                continue

        return None


def mark_success(
    stage: str,
    config_hash: str,
    output_dir: Union[str, Path],
    git_hash: Optional[str] = None,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> Path:
    """Mark a stage as successfully completed by writing _SUCCESS.json."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    success_file = out_dir / f"{stage}_SUCCESS.json"

    data: Dict[str, Any] = {
        "stage": stage,
        "config_hash": config_hash,
        "git_hash": git_hash,
        "timestamp": time.time(),
        "status": "SUCCESS",
    }
    if extra_meta:
        data.update(extra_meta)

    atomic_write_json(success_file, data)
    return success_file


def check_success(
    stage: str,
    config_hash: str,
    output_dir: Union[str, Path],
) -> bool:
    """Check if a stage completed successfully with matching config hash."""
    out_dir = Path(output_dir)
    success_file = out_dir / f"{stage}_SUCCESS.json"
    if not success_file.exists():
        # Fallback to shared _SUCCESS.json
        fallback_file = out_dir / "_SUCCESS.json"
        if fallback_file.exists():
            success_file = fallback_file
        else:
            return False

    try:
        with open(success_file, "r") as f:
            data = json.load(f)
        return data.get("stage") == stage and data.get("config_hash") == config_hash
    except Exception:
        return False


def save_checkpoint(
    stage: str,
    config_hash: str,
    data: Dict[str, Any],
    output_dir: Optional[Union[str, Path]] = None,
) -> None:
    """Convenience alias for main pipeline stage completion marking."""
    if output_dir is None:
        from .paths import get_paths
        output_dir = get_paths(require_dreamt=False).scratch_dir / "checkpoints"
    mark_success(stage, config_hash, output_dir, extra_meta=data)


def check_checkpoint(
    stage: str,
    config_hash: str,
    output_dir: Optional[Union[str, Path]] = None,
) -> bool:
    """Convenience alias for checking main pipeline stage completion."""
    if output_dir is None:
        from .paths import get_paths
        output_dir = get_paths(require_dreamt=False).scratch_dir / "checkpoints"
    return check_success(stage, config_hash, output_dir)


def load_checkpoint(
    stage: str,
    config_hash: str,
    output_dir: Optional[Union[str, Path]] = None,
) -> Optional[Dict[str, Any]]:
    """Convenience alias for reading stage checkpoint data."""
    if output_dir is None:
        from .paths import get_paths
        output_dir = get_paths(require_dreamt=False).scratch_dir / "checkpoints"
    out_dir = Path(output_dir)
    success_file = out_dir / f"{stage}_SUCCESS.json"
    if not success_file.exists():
        return None
    try:
        with open(success_file, "r") as f:
            data = json.load(f)
        if data.get("stage") == stage and data.get("config_hash") == config_hash:
            return data
        return None
    except Exception:
        return None
