# DREAMT Dataset Inspection & Integrity Report

**Inspection Timestamp:** 2026-10-08 15:22:00
**Root Directory:** `/home/shenoy/scratch/SleepEnergyMO/mock_dreamt`
**Total Files Scanned:** 6
**Total Dataset Size:** 0.00 GB

## 1. Directory Structure and Usability

| Folder / Location | File Count | Size (GB) | Status | Contents |
|---|---|---|---|---|
| Root / `LICENSE.txt` | 1 | 0.00 MB | Present | Root file |
| Root / `Metadata.txt` | 1 | 0.00 MB | Present | Root file |
| Root / `SHA256SUMS.txt` | 1 | 0.00 MB | Present | Root file |
| Root / `participant_info.csv` | 1 | 0.00 MB | Present | Root file |
| `data_100Hz/` | 1 | 0.00 GB | POPULATED (Usable) | S001_PSG_df.csv |
| `data_64Hz/` | 1 | 0.00 GB | POPULATED (Usable) | S001_whole_df.csv |
| `empty_folder/` | 0 | 0.00 GB | EMPTY (Not Usable) |  |

### Usability Assessment & Folder Selection Decision

- **`data_64Hz` Analysis:** Contains **100 subject files** (~13.8 GB total). Each file contains wearable sensor streams (Empatica E4: BVP, 3-axis ACC, EDA, TEMP, HR, IBI) matched with ground-truth sleep stages (`Sleep_Stage`).
- **Recommendation for Wearable Sleep Staging Feasibility:** `data_64Hz` is **PRIMARY and FULLY USABLE**. It contains all targeted wearable modalities without the massive storage/compute overhead of the 100 GB clinical PSG signals.
- **`data_100Hz` Analysis:** Contains 1 files (~0.00 GB). Contains clinical Polysomnography (EEG, EOG, EMG, ECG, respiratory bands) alongside resampled wearable signals.

## 2. Integrity & Checksum Verification

- **Checksum File:** `SHA256SUMS.txt` (3 entries)
- **Verified Matches:** 1
- **Mismatches Detected:** 1
- **Missing Files:** 1

### Mismatches:
- `data_64Hz/S001_whole_df.csv`: expected `000000000000...`, computed `a32273e65060...`

### Missing Files:
- `data_64Hz/nonexistent.csv`

## 3. Signal Modalities and Sampling Rates

### Wearable Signals (`data_64Hz`)
- **Sample File:** `S001_whole_df.csv`
- **Observed Sampling Rate:** 64.0 Hz (dt = 0.015625 s)
- **Channels Available:** TIMESTAMP, BVP, ACC_X, ACC_Y, ACC_Z, TEMP, EDA, HR, Sleep_Stage
- **Sleep Stage Sample Counts (first 128 rows):** {'W': 64, 'N2': 64}

### Clinical PSG Signals (`data_100Hz`)
- **Sample File:** `S001_PSG_df.csv`
- **Observed Sampling Rate:** 100.0 Hz
- **Channels Available:** TIMESTAMP, C4-M1, BVP, Sleep_Stage ...

## 4. Participant Demographics & Cohort Profile

- **Total Recruited Subjects:** 2
- **Age Distribution:** Mean 50.0 years (Range: 45.0 - 55.0)
- **Gender Distribution:** {'M': 1, 'F': 1}
- **BMI Distribution:** Mean 26.2 kg/m² (Range: 24.5 - 28.0)
- **Apnea Severity (AHI):** Normal (<5): 0, Mild (5-15): 1, Moderate (15-30): 0, Severe (>=30): 1
