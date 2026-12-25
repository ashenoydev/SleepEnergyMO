"""Atomic file writing utilities with fsync and safe fallback."""
import contextlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, IO, Iterator, Optional, Union


def _choose_temp_dir(target_path: Path, scratch_dir: Optional[Union[str, Path]] = None) -> Path:
    """Select temp directory; ensure same filesystem for os.replace if possible."""
    target_parent = target_path.parent
    target_parent.mkdir(parents=True, exist_ok=True)
    if scratch_dir is not None:
        scratch_p = Path(scratch_dir)
        scratch_p.mkdir(parents=True, exist_ok=True)
        try:
            # Check if scratch_dir and target_parent share the same filesystem device
            if scratch_p.stat().st_dev == target_parent.stat().st_dev:
                return scratch_p
        except OSError:
            pass
    return target_parent


def atomic_write(
    target_path: Union[str, Path],
    data: Union[bytes, str],
    scratch_dir: Optional[Union[str, Path]] = None,
) -> None:
    """Write data to target_path atomically using flush, fsync, and os.replace."""
    target_path = Path(target_path).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    mode = 'wb' if isinstance(data, bytes) else 'w'
    encoding = None if isinstance(data, bytes) else 'utf-8'
    temp_dir = _choose_temp_dir(target_path, scratch_dir)

    fd, temp_path = tempfile.mkstemp(
        dir=temp_dir, prefix=target_path.name + '.tmp.', text=not isinstance(data, bytes)
    )
    temp_p = Path(temp_path)
    try:
        with os.fdopen(fd, mode, encoding=encoding) as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())

        try:
            os.replace(temp_p, target_path)
        except OSError:
            # Fallback if cross-device or permission edge case
            fallback_dir = target_path.parent
            fd2, temp_path2 = tempfile.mkstemp(
                dir=fallback_dir, prefix=target_path.name + '.tmp.', text=not isinstance(data, bytes)
            )
            temp_p2 = Path(temp_path2)
            try:
                with os.fdopen(fd2, mode, encoding=encoding) as f2:
                    f2.write(data)
                    f2.flush()
                    os.fsync(f2.fileno())
                os.replace(temp_p2, target_path)
            finally:
                if temp_p2.exists():
                    temp_p2.unlink(missing_ok=True)
    finally:
        if temp_p.exists():
            temp_p.unlink(missing_ok=True)


def atomic_write_json(
    target_path: Union[str, Path],
    obj: Any,
    scratch_dir: Optional[Union[str, Path]] = None,
    indent: int = 2,
) -> None:
    """Serialize obj to formatted JSON and write atomically."""
    data = json.dumps(obj, indent=indent, sort_keys=True)
    atomic_write(target_path, data, scratch_dir=scratch_dir)


def atomic_save_torch(
    target_path: Union[str, Path],
    state_dict: Any,
    scratch_dir: Optional[Union[str, Path]] = None,
) -> None:
    """Save PyTorch state dict or object atomically with fsync and os.replace."""
    import torch

    target_path = Path(target_path).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = _choose_temp_dir(target_path, scratch_dir)

    fd, temp_path = tempfile.mkstemp(dir=temp_dir, prefix=target_path.name + '.tmp.')
    os.close(fd)
    temp_p = Path(temp_path)

    try:
        torch.save(state_dict, temp_p)
        with open(temp_p, 'rb') as f:
            os.fsync(f.fileno())

        try:
            os.replace(temp_p, target_path)
        except OSError:
            # Fallback to target parent directory
            fd2, temp_path2 = tempfile.mkstemp(dir=target_path.parent, prefix=target_path.name + '.tmp.')
            os.close(fd2)
            temp_p2 = Path(temp_path2)
            try:
                torch.save(state_dict, temp_p2)
                with open(temp_p2, 'rb') as f2:
                    os.fsync(f2.fileno())
                os.replace(temp_p2, target_path)
            finally:
                if temp_p2.exists():
                    temp_p2.unlink(missing_ok=True)
    finally:
        if temp_p.exists():
            temp_p.unlink(missing_ok=True)


@contextlib.contextmanager
def atomic_open(
    target_path: Union[str, Path],
    mode: str = 'w',
    scratch_dir: Optional[Union[str, Path]] = None,
    encoding: Optional[str] = 'utf-8',
) -> Iterator[IO]:
    """Context manager for atomic file writing."""
    target_path = Path(target_path).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)

    is_binary = 'b' in mode
    enc = None if is_binary else encoding
    temp_dir = _choose_temp_dir(target_path, scratch_dir)

    fd, temp_path = tempfile.mkstemp(
        dir=temp_dir, prefix=target_path.name + '.tmp.', text=not is_binary
    )
    temp_p = Path(temp_path)
    f = os.fdopen(fd, mode, encoding=enc)
    try:
        yield f
    except Exception:
        f.close()
        if temp_p.exists():
            temp_p.unlink(missing_ok=True)
        raise
    else:
        f.flush()
        os.fsync(f.fileno())
        f.close()
        try:
            os.replace(temp_p, target_path)
        except OSError:
            shutil.move(str(temp_p), str(target_path))
    finally:
        if temp_p.exists():
            temp_p.unlink(missing_ok=True)
