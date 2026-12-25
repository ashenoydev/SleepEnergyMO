"""Live progress and ETA tracking module."""
import os
import sys
import time
from collections import deque
from pathlib import Path
from typing import Callable, Deque, Optional, Union


def format_duration(seconds: float) -> str:
    """Format duration in seconds to HH:MM:SS."""
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


class StageProgress:
    """Tracks progress, rolling-average durations, stage ETA, and budget guards."""

    def __init__(
        self,
        stage_name: str,
        total_units: int,
        start_unit: int = 0,
        time_budget_seconds: Optional[float] = None,
        overall_pipeline_budget_seconds: Optional[float] = None,
        benchmark_seconds_per_unit: Optional[float] = None,
        k_window: int = 10,
        log_dir: Optional[Union[str, Path]] = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.stage_name = stage_name
        self.total_units = max(1, total_units)
        self.start_unit = start_unit
        self.current_unit = start_unit
        self.time_budget_seconds = time_budget_seconds
        self.overall_pipeline_budget_seconds = overall_pipeline_budget_seconds
        self.benchmark_seconds_per_unit = benchmark_seconds_per_unit
        self.k_window = k_window
        self.log_dir = Path(log_dir) if log_dir else None
        self.clock = clock

        self.start_time = self.clock()
        self.last_update_time = self.start_time
        self.durations: Deque[float] = deque(maxlen=k_window)
        self.budget_warning_issued = False

        if self.log_dir:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            self._log_file = self.log_dir / f"{self.stage_name}_progress.log"
        else:
            self._log_file = None

        # Print and log initial benchmark status before first unit if available
        initial_msg = self.get_initial_status()
        self._write_msg(initial_msg)

    def _write_msg(self, msg: str) -> None:
        print(msg, flush=True)
        if self._log_file:
            try:
                with open(self._log_file, "a") as f:
                    f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
            except OSError:
                pass

    def get_initial_status(self) -> str:
        """Construct status string prior to completing any unit."""
        remaining_units = max(0, self.total_units - self.start_unit)
        elapsed_str = format_duration(0.0)

        if self.benchmark_seconds_per_unit is not None:
            stage_eta = self.benchmark_seconds_per_unit * remaining_units
            eta_str = f"ESTIMATE (benchmark) {format_duration(stage_eta)}"
            avg_str = f"{self.benchmark_seconds_per_unit:.2f}s/unit (benchmark)"
        else:
            eta_str = "PENDING"
            avg_str = "N/A"

        budget_str = (
            format_duration(self.time_budget_seconds)
            if self.time_budget_seconds is not None
            else "N/A"
        )
        pipeline_eta_str = (
            format_duration(self.overall_pipeline_budget_seconds)
            if self.overall_pipeline_budget_seconds is not None
            else (eta_str if "ESTIMATE" in eta_str else "N/A")
        )

        return (
            f"[{self.stage_name}] unit {self.start_unit}/{self.total_units} | "
            f"elapsed {elapsed_str} | rolling-avg {avg_str} | "
            f"ETA {eta_str} | budget remaining {budget_str} | "
            f"overall pipeline ETA {pipeline_eta_str}"
        )

    def update(self, unit_index: Optional[int] = None) -> str:
        """
        Record completion of a unit and return formatted progress string.
        
        Args:
            unit_index: Current completed unit count (1-based). If None, increments current_unit.
        """
        now = self.clock()
        duration = max(0.0, now - self.last_update_time)
        self.durations.append(duration)
        self.last_update_time = now

        if unit_index is not None:
            self.current_unit = unit_index
        else:
            self.current_unit += 1

        elapsed = max(0.0, now - self.start_time)
        remaining_units = max(0, self.total_units - self.current_unit)

        if len(self.durations) > 0:
            avg_duration = sum(self.durations) / len(self.durations)
            stage_eta = avg_duration * remaining_units
            eta_str = format_duration(stage_eta)
            avg_str = f"{avg_duration:.2f}s/unit"
        elif self.benchmark_seconds_per_unit is not None:
            avg_duration = self.benchmark_seconds_per_unit
            stage_eta = avg_duration * remaining_units
            eta_str = f"ESTIMATE (benchmark) {format_duration(stage_eta)}"
            avg_str = f"{avg_duration:.2f}s/unit (benchmark)"
        else:
            avg_duration = 0.0
            stage_eta = 0.0
            eta_str = "00:00:00"
            avg_str = "0.00s/unit"

        elapsed_str = format_duration(elapsed)

        if self.time_budget_seconds is not None:
            budget_remaining = max(0.0, self.time_budget_seconds - elapsed)
            budget_str = format_duration(budget_remaining)
        else:
            budget_remaining = None
            budget_str = "N/A"

        if self.overall_pipeline_budget_seconds is not None:
            pipeline_remaining = max(0.0, self.overall_pipeline_budget_seconds - elapsed)
            pipeline_eta_str = format_duration(pipeline_remaining)
        else:
            pipeline_eta_str = eta_str

        msg = (
            f"[{self.stage_name}] unit {self.current_unit}/{self.total_units} | "
            f"elapsed {elapsed_str} | rolling-avg {avg_str} | "
            f"ETA {eta_str} | budget remaining {budget_str} | "
            f"overall pipeline ETA {pipeline_eta_str}"
        )

        if budget_remaining is not None and stage_eta > budget_remaining:
            warning = " | WARNING: Projected finish exceeds stage budget!"
            msg += warning
            self.budget_warning_issued = True

        self._write_msg(msg)
        return msg

    def finish(self) -> str:
        """Mark stage finished."""
        now = self.clock()
        elapsed = max(0.0, now - self.start_time)
        msg = f"[{self.stage_name}] FINISHED | total elapsed {format_duration(elapsed)}"
        self._write_msg(msg)
        return msg
