"""
Subject data loader, 30-second epoch windowing, label harmonization, and exclusion logging.
"""

import csv
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from sleepmo.io.paths import get_dreamt_path, get_paths

# Standard 5-class sleep stage mapping
STAGE_MAP: Dict[str, int] = {
    "W": 0,
    "N1": 1,
    "N2": 2,
    "N3": 3,
    "R": 4,
}

EXCLUDED_LABEL = -1


class SubjectLoader:
    def __init__(
        self,
        dreamt_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        epoch_seconds: int = 30,
        sampling_rate: int = 64,
    ):
        self.dreamt_dir = dreamt_dir or get_dreamt_path()
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            self.output_dir = get_paths(require_dreamt=False).output_dir
        self.epoch_seconds = epoch_seconds
        self.sampling_rate = sampling_rate
        self.epoch_samples = epoch_seconds * sampling_rate  # 1920 samples
        self.data_dir = self.dreamt_dir / "data_64Hz"

        self.exclusions_file = self.output_dir / "exclusions.csv"
        self._init_exclusions_file()

    def _init_exclusions_file(self) -> None:
        """Initialize exclusions CSV file with header if not present."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        if not self.exclusions_file.exists():
            with open(self.exclusions_file, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["subject_id", "epoch_idx", "timestamp_start", "raw_label", "reason"])

    def log_exclusion(
        self, subject_id: str, epoch_idx: int, timestamp: float, raw_label: str, reason: str
    ) -> None:
        """Append an excluded epoch to exclusions.csv."""
        with open(self.exclusions_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([subject_id, epoch_idx, round(timestamp, 2), raw_label, reason])

    def get_subject_files(self) -> List[Path]:
        """Return sorted list of all available 64Hz subject CSV files."""
        if not self.data_dir.exists():
            return []
        return sorted(self.data_dir.glob("*.csv"))

    def load_subject_raw(self, subject_path_or_id: Union[str, Path], nrows: Optional[int] = None) -> pd.DataFrame:
        """Load raw CSV data for a subject."""
        if isinstance(subject_path_or_id, Path):
            path = subject_path_or_id
        elif isinstance(subject_path_or_id, str):
            if subject_path_or_id.endswith(".csv"):
                path = self.data_dir / subject_path_or_id
            else:
                path = self.data_dir / f"{subject_path_or_id}_whole_df.csv"
        else:
            raise ValueError(f"Invalid subject identifier: {subject_path_or_id}")

        if not path.exists():
            raise FileNotFoundError(f"Subject file not found: {path}")

        cols = [
            "TIMESTAMP", "BVP", "ACC_X", "ACC_Y", "ACC_Z",
            "TEMP", "EDA", "HR", "Sleep_Stage"
        ]
        return pd.read_csv(path, usecols=lambda c: c in cols, nrows=nrows)

    def extract_epochs(
        self,
        subject_path_or_id: Union[str, Path],
        max_epochs: Optional[int] = None,
        skip_excluded: bool = False,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Split a subject recording into 30-second epochs.
        Yields epoch dictionaries with signals and harmonized sleep labels.
        """
        if isinstance(subject_path_or_id, Path):
            subject_id = subject_path_or_id.stem.split("_")[0]
        else:
            subject_id = str(subject_path_or_id).split("_")[0]

        df = self.load_subject_raw(subject_path_or_id)
        n_samples = len(df)
        total_epochs = n_samples // self.epoch_samples

        if max_epochs is not None:
            total_epochs = min(total_epochs, max_epochs)

        for ep_idx in range(total_epochs):
            start_i = ep_idx * self.epoch_samples
            end_i = start_i + self.epoch_samples
            chunk = df.iloc[start_i:end_i]

            t_start = float(chunk["TIMESTAMP"].iloc[0]) if "TIMESTAMP" in chunk else ep_idx * 30.0

            # Label determination by majority vote within 30-second epoch
            raw_labels = chunk["Sleep_Stage"].astype(str).tolist()
            # Find mode / most frequent label in epoch
            counts: Dict[str, int] = {}
            for lbl in raw_labels:
                counts[lbl] = counts.get(lbl, 0) + 1
            most_frequent_raw = max(counts, key=counts.get)

            if most_frequent_raw == "P":
                reason = "preparation_stage_P"
                self.log_exclusion(subject_id, ep_idx, t_start, most_frequent_raw, reason)
                harmonized_label = EXCLUDED_LABEL
            elif most_frequent_raw in STAGE_MAP:
                harmonized_label = STAGE_MAP[most_frequent_raw]
            else:
                reason = f"unrecognized_or_missing_label_{most_frequent_raw}"
                self.log_exclusion(subject_id, ep_idx, t_start, most_frequent_raw, reason)
                harmonized_label = EXCLUDED_LABEL

            if skip_excluded and harmonized_label == EXCLUDED_LABEL:
                continue

            epoch_data = {
                "subject_id": subject_id,
                "epoch_idx": ep_idx,
                "timestamp_start": t_start,
                "label": harmonized_label,
                "raw_label": most_frequent_raw,
                "bvp": chunk["BVP"].ffill().bfill().to_numpy(dtype=np.float32),
                "acc_x": chunk["ACC_X"].ffill().bfill().to_numpy(dtype=np.float32),
                "acc_y": chunk["ACC_Y"].ffill().bfill().to_numpy(dtype=np.float32),
                "acc_z": chunk["ACC_Z"].ffill().bfill().to_numpy(dtype=np.float32),
                "temp": chunk["TEMP"].ffill().bfill().to_numpy(dtype=np.float32),
                "eda": chunk["EDA"].ffill().bfill().to_numpy(dtype=np.float32),
                "hr": chunk["HR"].ffill().bfill().to_numpy(dtype=np.float32),
            }

            yield epoch_data
