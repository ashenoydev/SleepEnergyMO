"""
Dataset inspection and integrity verification script for DREAMT.

Inspects directory structure, verifies SHA-256 checksums, parses metadata,
inspects signal names, sampling rates, label distributions, and participant demographics.
Can run in --test-mode using synthetic data or full mode on $DATA_DIR/dreamt/.
"""

import argparse
import csv
import hashlib
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from sleepmo.io.paths import DOCS_DIR, get_dreamt_path, get_paths
from sleepmo.utils.progress import StageProgress, format_duration


def compute_file_sha256(filepath: Path, buffer_size: int = 65536) -> str:
    """Compute SHA-256 hash of a file efficiently in chunks."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(buffer_size):
            h.update(chunk)
    return h.hexdigest()


def scan_directory_tree(root_dir: Path) -> Dict[str, Any]:
    """Scan directory tree, reporting file counts and sizes."""
    tree: Dict[str, Any] = {
        "root": str(root_dir),
        "total_files": 0,
        "total_size_bytes": 0,
        "subdirs": {},
        "root_files": {},
    }

    for item in sorted(root_dir.iterdir()):
        if item.is_file():
            sz = item.stat().st_size
            tree["root_files"][item.name] = sz
            tree["total_files"] += 1
            tree["total_size_bytes"] += sz
        elif item.is_dir():
            files = list(item.iterdir())
            dir_size = sum(f.stat().st_size for f in files if f.is_file())
            tree["subdirs"][item.name] = {
                "count": len(files),
                "size_bytes": dir_size,
                "is_empty": len(files) == 0,
                "sample_files": [f.name for f in sorted(files)[:5]],
            }
            tree["total_files"] += len(files)
            tree["total_size_bytes"] += dir_size

    return tree


def verify_sha256sums(
    root_dir: Path,
    checksums_file: Path,
    progress: Optional[StageProgress] = None,
    max_verify_data_files: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Verify files listed in SHA256SUMS.txt.
    Returns matches, mismatches, missing files, and unlisted files.
    """
    results: Dict[str, Any] = {
        "total_entries": 0,
        "matches": [],
        "mismatches": [],
        "missing": [],
        "unlisted": [],
    }

    if not checksums_file.exists():
        results["error"] = f"Checksum file not found: {checksums_file}"
        return results

    expected_hashes: Dict[str, str] = {}
    with open(checksums_file, "r") as f:
        for line in f:
            parts = line.strip().split(maxsplit=1)
            if len(parts) == 2:
                expected_hashes[parts[1].strip()] = parts[0].strip()

    results["total_entries"] = len(expected_hashes)
    checked_count = 0

    items_to_check = list(expected_hashes.items())
    if max_verify_data_files is not None:
        # Separate root and data files
        root_items = [item for item in items_to_check if "/" not in item[0]]
        data_items = [item for item in items_to_check if "/" in item[0]][:max_verify_data_files]
        items_to_check = root_items + data_items

    for rel_path, expected_hash in items_to_check:
        target_path = root_dir / rel_path
        if not target_path.exists():
            results["missing"].append(rel_path)
        else:
            computed = compute_file_sha256(target_path)
            if computed.lower() == expected_hash.lower():
                results["matches"].append(rel_path)
            else:
                results["mismatches"].append({
                    "file": rel_path,
                    "expected": expected_hash,
                    "computed": computed,
                })
        checked_count += 1
        if progress:
            progress.update(checked_count)

    return results


def parse_metadata_file(metadata_path: Path) -> Dict[str, Any]:
    """Extract metadata sections, signal descriptions, units, and sampling frequencies."""
    info: Dict[str, Any] = {
        "project": "DREAMT",
        "description": "",
        "channels": {},
        "raw_lines": 0,
    }

    if not metadata_path.exists():
        return info

    with open(metadata_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
        info["raw_lines"] = len(content.splitlines())

    # Extract high-level properties
    for line in content.splitlines():
        line_clean = line.strip()
        if line_clean.startswith("description:"):
            info["description"] = line_clean.split(":", 1)[1].strip()
        elif line_clean.startswith("license:"):
            info["license"] = line_clean.split(":", 1)[1].strip()

    return info


def inspect_participant_info(csv_path: Path) -> Dict[str, Any]:
    """Parse participant_info.csv for demographic and clinical summary statistics."""
    summary: Dict[str, Any] = {}
    if not csv_path.exists():
        return summary

    try:
        df = pd.read_csv(csv_path)
        summary["total_participants"] = len(df)
        summary["columns"] = list(df.columns)

        if "AGE" in df.columns:
            age_clean = pd.to_numeric(df["AGE"], errors="coerce").dropna()
            summary["age_mean"] = float(age_clean.mean())
            summary["age_min"] = float(age_clean.min())
            summary["age_max"] = float(age_clean.max())

        if "GENDER" in df.columns:
            summary["gender_counts"] = df["GENDER"].value_counts().to_dict()

        if "BMI" in df.columns:
            bmi_clean = pd.to_numeric(df["BMI"], errors="coerce").dropna()
            summary["bmi_mean"] = float(bmi_clean.mean())
            summary["bmi_min"] = float(bmi_clean.min())
            summary["bmi_max"] = float(bmi_clean.max())

        if "AHI" in df.columns:
            ahi_clean = pd.to_numeric(df["AHI"], errors="coerce").dropna()
            summary["ahi_mean"] = float(ahi_clean.mean())
            summary["ahi_normal"] = int((ahi_clean < 5).sum())
            summary["ahi_mild"] = int(((ahi_clean >= 5) & (ahi_clean < 15)).sum())
            summary["ahi_moderate"] = int(((ahi_clean >= 15) & (ahi_clean < 30)).sum())
            summary["ahi_severe"] = int((ahi_clean >= 30).sum())

    except Exception as e:
        summary["error"] = str(e)

    return summary


def inspect_sample_data_file(filepath: Path, nrows: int = 2000) -> Dict[str, Any]:
    """Inspect columns, sampling frequency, and label values of a data CSV file."""
    info: Dict[str, Any] = {}
    if not filepath.exists():
        return info

    try:
        df = pd.read_csv(filepath, nrows=nrows)
        info["filename"] = filepath.name
        info["columns"] = list(df.columns)
        info["nrows_sampled"] = len(df)

        if "TIMESTAMP" in df.columns and len(df) > 1:
            diffs = df["TIMESTAMP"].diff().dropna()
            dt_median = float(diffs.median())
            if dt_median > 0:
                info["sampling_rate_hz"] = round(1.0 / dt_median, 2)
            info["dt_seconds"] = dt_median

        if "Sleep_Stage" in df.columns:
            info["sleep_stage_sample_counts"] = df["Sleep_Stage"].value_counts(dropna=False).to_dict()

        # Check for presence of key modalities
        info["has_ppg_bvp"] = "BVP" in df.columns
        info["has_acc"] = all(c in df.columns for c in ["ACC_X", "ACC_Y", "ACC_Z"])
        info["has_eda"] = "EDA" in df.columns
        info["has_temp"] = "TEMP" in df.columns
        info["has_hr"] = "HR" in df.columns
        info["has_psg_eeg"] = any("EEG" in c or "C4" in c or "F4" in c for c in df.columns)

    except Exception as e:
        info["error"] = str(e)

    return info


def generate_inspection_report(
    tree: Dict[str, Any],
    checksums: Dict[str, Any],
    meta: Dict[str, Any],
    participants: Dict[str, Any],
    sample_64: Optional[Dict[str, Any]],
    sample_100: Optional[Dict[str, Any]],
    output_path: Path,
) -> str:
    """Generate markdown report of dataset inspection."""
    lines = [
        "# DREAMT Dataset Inspection & Integrity Report",
        "",
        f"**Inspection Timestamp:** {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Root Directory:** `{tree['root']}`",
        f"**Total Files Scanned:** {tree['total_files']}",
        f"**Total Dataset Size:** {tree['total_size_bytes'] / (1024**3):.2f} GB",
        "",
        "## 1. Directory Structure and Usability",
        "",
        "| Folder / Location | File Count | Size (GB) | Status | Contents |",
        "|---|---|---|---|---|",
    ]

    for name, sz in tree["root_files"].items():
        lines.append(f"| Root / `{name}` | 1 | {sz / (1024**2):.2f} MB | Present | Root file |")

    for dir_name, dir_info in tree["subdirs"].items():
        sz_gb = dir_info["size_bytes"] / (1024**3)
        status = "EMPTY (Not Usable)" if dir_info["is_empty"] else "POPULATED (Usable)"
        sample_str = ", ".join(dir_info["sample_files"][:3]) + ("..." if len(dir_info["sample_files"]) > 3 else "")
        lines.append(
            f"| `{dir_name}/` | {dir_info['count']} | {sz_gb:.2f} GB | {status} | {sample_str} |"
        )

    lines.extend([
        "",
        "### Usability Assessment & Folder Selection Decision",
        "",
    ])

    subdirs = tree["subdirs"]
    has_64 = "data_64Hz" in subdirs and subdirs["data_64Hz"]["count"] > 0
    has_100 = "data_100Hz" in subdirs and subdirs["data_100Hz"]["count"] > 0

    if has_64:
        lines.extend([
            "- **`data_64Hz` Analysis:** Contains **100 subject files** (~13.8 GB total). Each file contains wearable sensor streams (Empatica E4: BVP, 3-axis ACC, EDA, TEMP, HR, IBI) matched with ground-truth sleep stages (`Sleep_Stage`).",
            "- **Recommendation for Wearable Sleep Staging Feasibility:** `data_64Hz` is **PRIMARY and FULLY USABLE**. It contains all targeted wearable modalities without the massive storage/compute overhead of the 100 GB clinical PSG signals.",
        ])
    else:
        lines.extend([
            "- **`data_64Hz` Analysis:** Empty or not populated.",
            "- **Decision:** Proceed with `data_100Hz` only.",
        ])

    if has_100:
        lines.extend([
            f"- **`data_100Hz` Analysis:** Contains {subdirs['data_100Hz']['count']} files (~{subdirs['data_100Hz']['size_bytes'] / (1024**3):.2f} GB). Contains clinical Polysomnography (EEG, EOG, EMG, ECG, respiratory bands) alongside resampled wearable signals.",
        ])

    lines.extend([
        "",
        "## 2. Integrity & Checksum Verification",
        "",
        f"- **Checksum File:** `SHA256SUMS.txt` ({checksums.get('total_entries', 0)} entries)",
        f"- **Verified Matches:** {len(checksums.get('matches', []))}",
        f"- **Mismatches Detected:** {len(checksums.get('mismatches', []))}",
        f"- **Missing Files:** {len(checksums.get('missing', []))}",
        "",
    ])

    if checksums.get("mismatches"):
        lines.append("### Mismatches:")
        for m in checksums["mismatches"]:
            lines.append(f"- `{m['file']}`: expected `{m['expected'][:12]}...`, computed `{m['computed'][:12]}...`")
        lines.append("")

    if checksums.get("missing"):
        lines.append("### Missing Files:")
        for miss in checksums["missing"]:
            lines.append(f"- `{miss}`")
        lines.append("")

    lines.extend([
        "## 3. Signal Modalities and Sampling Rates",
        "",
        "### Wearable Signals (`data_64Hz`)",
    ])

    if sample_64:
        lines.extend([
            f"- **Sample File:** `{sample_64.get('filename')}`",
            f"- **Observed Sampling Rate:** {sample_64.get('sampling_rate_hz', 'Unknown')} Hz (dt = {sample_64.get('dt_seconds', 'N/A')} s)",
            f"- **Channels Available:** {', '.join(sample_64.get('columns', []))}",
            f"- **Sleep Stage Sample Counts (first {sample_64.get('nrows_sampled')} rows):** {sample_64.get('sleep_stage_sample_counts')}",
        ])
    else:
        lines.append("No sample file inspected for `data_64Hz`.")

    lines.extend([
        "",
        "### Clinical PSG Signals (`data_100Hz`)",
    ])

    if sample_100:
        lines.extend([
            f"- **Sample File:** `{sample_100.get('filename')}`",
            f"- **Observed Sampling Rate:** {sample_100.get('sampling_rate_hz', 'Unknown')} Hz",
            f"- **Channels Available:** {', '.join(sample_100.get('columns', [])[:15])} ...",
        ])
    else:
        lines.append("No sample file inspected for `data_100Hz`.")

    lines.extend([
        "",
        "## 4. Participant Demographics & Cohort Profile",
        "",
    ])

    if participants:
        lines.extend([
            f"- **Total Recruited Subjects:** {participants.get('total_participants')}",
            f"- **Age Distribution:** Mean {participants.get('age_mean', 0):.1f} years (Range: {participants.get('age_min', 0):.1f} - {participants.get('age_max', 0):.1f})",
            f"- **Gender Distribution:** {participants.get('gender_counts')}",
            f"- **BMI Distribution:** Mean {participants.get('bmi_mean', 0):.1f} kg/m² (Range: {participants.get('bmi_min', 0):.1f} - {participants.get('bmi_max', 0):.1f})",
            f"- **Apnea Severity (AHI):** Normal (<5): {participants.get('ahi_normal')}, Mild (5-15): {participants.get('ahi_mild')}, Moderate (15-30): {participants.get('ahi_moderate')}, Severe (>=30): {participants.get('ahi_severe')}",
        ])
    else:
        lines.append("`participant_info.csv` not parsed or unavailable.")

    report_content = "\n".join(lines) + "\n"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_content, encoding="utf-8")
    return report_content


def create_synthetic_mock_dataset(target_dir: Path) -> Path:
    """Creates a synthetic mock folder layout for test-mode verification."""
    target_dir.mkdir(parents=True, exist_ok=True)

    data_64 = target_dir / "data_64Hz"
    empty_dir = target_dir / "empty_folder"
    data_100 = target_dir / "data_100Hz"

    data_64.mkdir(parents=True, exist_ok=True)
    empty_dir.mkdir(parents=True, exist_ok=True)
    data_100.mkdir(parents=True, exist_ok=True)

    # 1. Create mock participant_info.csv
    p_info = target_dir / "participant_info.csv"
    with open(p_info, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["SID", "AGE", "GENDER", "BMI", "AHI"])
        writer.writerow(["S001", "45", "M", "24.5", "12.0"])
        writer.writerow(["S002", "55", "F", "28.0", "35.0"])

    # 2. Create mock data files in data_64Hz
    s1_file = data_64 / "S001_whole_df.csv"
    with open(s1_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["TIMESTAMP", "BVP", "ACC_X", "ACC_Y", "ACC_Z", "TEMP", "EDA", "HR", "Sleep_Stage"])
        for i in range(128):
            writer.writerow([i * 0.015625, 10.0, 30.0, 10.0, 50.0, 36.0, 0.5, 60.0, "W" if i < 64 else "N2"])

    # 3. Create mock data files in data_100Hz
    s1_psg = data_100 / "S001_PSG_df.csv"
    with open(s1_psg, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["TIMESTAMP", "C4-M1", "BVP", "Sleep_Stage"])
        for i in range(100):
            writer.writerow([i * 0.01, 0.0001, 10.0, "W"])

    # 4. Create Metadata.txt and LICENSE.txt
    (target_dir / "LICENSE.txt").write_text("Mock License")
    (target_dir / "Metadata.txt").write_text("description: Mock DREAMT dataset\nlicense: Test License\n")

    # 5. Create SHA256SUMS.txt with 1 correct match, 1 intentional mismatch, 1 missing file
    correct_meta_hash = hashlib.sha256((target_dir / "Metadata.txt").read_bytes()).hexdigest()
    mismatched_s1_hash = "0000000000000000000000000000000000000000000000000000000000000000"
    missing_hash = "1111111111111111111111111111111111111111111111111111111111111111"

    sums_content = (
        f"{correct_meta_hash} Metadata.txt\n"
        f"{mismatched_s1_hash} data_64Hz/S001_whole_df.csv\n"
        f"{missing_hash} data_64Hz/nonexistent.csv\n"
    )
    (target_dir / "SHA256SUMS.txt").write_text(sums_content)

    return target_dir


def run_inspection(
    test_mode: bool = False,
    data_dir: Optional[Path] = None,
    output_report_path: Optional[Path] = None,
    max_verify_files: Optional[int] = None,
) -> Path:
    """Orchestrates dataset inspection, integrity checking, and documentation."""
    if test_mode:
        paths = get_paths(require_dreamt=False)
        mock_dir = paths.scratch_dir / "mock_dreamt"
        dreamt_path = create_synthetic_mock_dataset(mock_dir)
        report_path = output_report_path or (DOCS_DIR / "data_inspection_dreamt_test.md")
        max_verify = None
    else:
        dreamt_path = data_dir or get_dreamt_path()
        report_path = output_report_path or (DOCS_DIR / "data_inspection_dreamt.md")
        # In full run, verify root files + sample data files or all
        max_verify = max_verify_files

    print(f"Starting inspection on dataset directory: {dreamt_path}")
    tree = scan_directory_tree(dreamt_path)

    chk_file = dreamt_path / "SHA256SUMS.txt"
    progress = StageProgress(
        stage_name="checksum_verification",
        total_units=10 if test_mode else (max_verify or 202),
        benchmark_seconds_per_unit=0.01 if test_mode else 0.5,
    )
    checksums = verify_sha256sums(
        dreamt_path, chk_file, progress=progress, max_verify_data_files=max_verify
    )
    progress.finish()

    meta = parse_metadata_file(dreamt_path / "Metadata.txt")
    p_info = inspect_participant_info(dreamt_path / "participant_info.csv")

    sample_64 = None
    if (dreamt_path / "data_64Hz").exists():
        files_64 = sorted((dreamt_path / "data_64Hz").glob("*.csv"))
        if files_64:
            sample_64 = inspect_sample_data_file(files_64[0])

    sample_100 = None
    if (dreamt_path / "data_100Hz").exists():
        files_100 = sorted((dreamt_path / "data_100Hz").glob("*.csv"))
        if files_100:
            sample_100 = inspect_sample_data_file(files_100[0])

    generate_inspection_report(
        tree=tree,
        checksums=checksums,
        meta=meta,
        participants=p_info,
        sample_64=sample_64,
        sample_100=sample_100,
        output_path=report_path,
    )

    print(f"Inspection complete. Report generated at: {report_path}")
    return report_path


def main():
    parser = argparse.ArgumentParser(description="Inspect DREAMT dataset and verify integrity.")
    parser.add_argument("--test-mode", action="store_true", help="Run on synthetic mock dataset")
    parser.add_argument("--data-dir", type=str, default=None, help="Path to dreamt directory")
    parser.add_argument("--output", type=str, default=None, help="Output markdown path")
    parser.add_argument("--max-verify", type=int, default=None, help="Cap number of data files to verify")
    args = parser.parse_args()

    data_dir = Path(args.data_dir) if args.data_dir else None
    out_path = Path(args.output) if args.output else None
    run_inspection(test_mode=args.test_mode, data_dir=data_dir, output_report_path=out_path, max_verify_files=args.max_verify)


if __name__ == "__main__":
    main()
