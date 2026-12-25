"""
Fault-tolerant PyTorch training template.

Provides ResumableTrainer with rotating checkpoints, RNG state preservation,
resource constraints (thread limits, niceness, VRAM fraction), and epoch ETA.
This is a tested template for future deep baselines; the main study uses LightGBM.
"""

import os
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import torch
import torch.nn as nn

from sleepmo.io.checkpoint import CheckpointManager, ConfigHashMismatchError, compute_config_hash
from sleepmo.utils.progress import StageProgress


class ResumableTrainer:
    """Fault-tolerant trainer with atomic checkpoint rotation and resource limits."""

    def __init__(
        self,
        model: nn.Module,
        optimizer: torch.optim.Optimizer,
        scheduler: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None,
        scratch_dir: Union[str, Path] = "scratch",
        name: str = "model",
        max_epochs: int = 100,
        device: str = "cpu",
        vram_fraction: float = 0.85,
        max_workers: int = 16,
    ):
        self.model = model
        self.optimizer = optimizer
        self.scheduler = scheduler
        self.config = config or {}
        self.scratch_dir = Path(scratch_dir)
        self.name = name
        self.max_epochs = max_epochs
        self.device = device
        self.vram_fraction = vram_fraction
        self.max_workers = max_workers

        # Apply resource caps
        os.environ["OMP_NUM_THREADS"] = str(max_workers)
        os.environ["MKL_NUM_THREADS"] = str(max_workers)
        try:
            os.nice(5)
        except (PermissionError, OSError):
            pass

        if "cuda" in str(self.device) and torch.cuda.is_available():
            try:
                torch.cuda.set_per_process_memory_fraction(self.vram_fraction)
            except Exception:
                pass

        self.model = self.model.to(self.device)
        self.config_hash = compute_config_hash(self.config)
        self.checkpoint_manager = CheckpointManager(
            name=self.name, scratch_dir=self.scratch_dir, keep=2
        )

    def _get_rng_states(self) -> Dict[str, Any]:
        """Capture all random number generator states."""
        states = {
            "python": random.getstate(),
            "numpy": np.random.get_state(),
            "torch": torch.get_rng_state(),
        }
        if torch.cuda.is_available():
            states["torch_cuda"] = torch.cuda.get_rng_state()
        return states

    def _set_rng_states(self, states: Dict[str, Any]) -> None:
        """Restore all random number generator states."""
        if "python" in states:
            random.setstate(states["python"])
        if "numpy" in states:
            np.random.set_state(states["numpy"])
        if "torch" in states:
            torch.set_rng_state(states["torch"])
        if "torch_cuda" in states and torch.cuda.is_available():
            torch.cuda.set_rng_state(states["torch_cuda"])

    def train(
        self,
        train_loader: Any,
        val_loader: Optional[Any] = None,
        progress_callback: Optional[Any] = None,
        force_restart: bool = False,
        stop_after_epoch: Optional[int] = None,
    ) -> Dict[str, List[float]]:
        """
        Execute training loop with resumption and epoch-level checkpointing.
        
        Args:
            train_loader: Iterable yielding (inputs, targets)
            val_loader: Optional validation loader
            progress_callback: Optional callable(epoch, loss)
            force_restart: Ignore existing checkpoints if True
            stop_after_epoch: If set, stop immediately after this epoch (for interrupt simulation)
        """
        start_epoch = 0
        history: Dict[str, List[float]] = {"loss": [], "val_loss": []}

        # Check for existing checkpoint
        if not force_restart and self.checkpoint_manager.exists():
            loaded = self.checkpoint_manager.load(config_hash=self.config_hash)
            if loaded is not None:
                state_dict, metadata = loaded
                self.model.load_state_dict(state_dict["model_state"])
                self.optimizer.load_state_dict(state_dict["optimizer_state"])
                if self.scheduler is not None and state_dict.get("scheduler_state") is not None:
                    self.scheduler.load_state_dict(state_dict["scheduler_state"])
                if "rng_states" in state_dict:
                    self._set_rng_states(state_dict["rng_states"])
                if "history" in state_dict:
                    history = state_dict["history"]
                start_epoch = state_dict["epoch"] + 1

        if start_epoch >= self.max_epochs:
            return history

        progress = StageProgress(
            stage_name=f"train_{self.name}",
            total_units=self.max_epochs,
            start_unit=start_epoch,
            log_dir=self.scratch_dir / "logs",
        )

        for epoch in range(start_epoch, self.max_epochs):
            self.model.train()
            epoch_loss = 0.0
            steps = 0

            for batch in train_loader:
                if isinstance(batch, (tuple, list)):
                    inputs, targets = batch[0].to(self.device), batch[1].to(self.device)
                else:
                    inputs, targets = batch.to(self.device), batch.to(self.device)

                self.optimizer.zero_grad()
                outputs = self.model(inputs)
                loss = nn.functional.mse_loss(outputs, targets)
                loss.backward()
                self.optimizer.step()

                epoch_loss += loss.item()
                steps += 1

            avg_loss = epoch_loss / max(1, steps)
            history["loss"].append(avg_loss)

            if val_loader is not None:
                self.model.eval()
                val_loss = 0.0
                val_steps = 0
                with torch.no_grad():
                    for batch in val_loader:
                        if isinstance(batch, (tuple, list)):
                            inputs, targets = batch[0].to(self.device), batch[1].to(self.device)
                        else:
                            inputs, targets = batch.to(self.device), batch.to(self.device)
                        outputs = self.model(inputs)
                        v_loss = nn.functional.mse_loss(outputs, targets)
                        val_loss += v_loss.item()
                        val_steps += 1
                avg_val_loss = val_loss / max(1, val_steps)
                history["val_loss"].append(avg_val_loss)

            if self.scheduler is not None:
                self.scheduler.step()

            # End of epoch atomic checkpoint save
            state = {
                "epoch": epoch,
                "model_state": self.model.state_dict(),
                "optimizer_state": self.optimizer.state_dict(),
                "scheduler_state": self.scheduler.state_dict() if self.scheduler else None,
                "rng_states": self._get_rng_states(),
                "config_hash": self.config_hash,
                "history": history,
            }
            metadata = {
                "epoch": epoch,
                "loss": avg_loss,
                "config_hash": self.config_hash,
            }
            self.checkpoint_manager.save(state, metadata)

            progress.update(epoch + 1)
            if progress_callback:
                progress_callback(epoch, avg_loss)

            if stop_after_epoch is not None and epoch == stop_after_epoch:
                break

        progress.finish()
        return history


def test_mode_model() -> nn.Module:
    """Constructs a tiny 2-layer MLP suitable for testing."""
    return nn.Sequential(
        nn.Linear(10, 4),
        nn.ReLU(),
        nn.Linear(4, 1),
    )
