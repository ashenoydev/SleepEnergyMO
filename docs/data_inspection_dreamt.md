# DREAMT Dataset Inspection & Integrity Report

**Inspection Timestamp:** 2026-10-08 15:34:53
**Root Directory:** `/data/shenoy_workspace/Syncthing/Heavy_Data/SleepEnergyMO/dreamt`
**Total Files Scanned:** 204
**Total Dataset Size:** 113.66 GB

## 1. Directory Structure and Usability

| Folder / Location | File Count | Size (GB) | Status | Contents |
|---|---|---|---|---|
| Root / `LICENSE.txt` | 1 | 0.00 MB | Present | Root file |
| Root / `Metadata.txt` | 1 | 0.01 MB | Present | Root file |
| Root / `SHA256SUMS.txt` | 1 | 0.02 MB | Present | Root file |
| Root / `participant_info.csv` | 1 | 0.01 MB | Present | Root file |
| `data_100Hz/` | 100 | 100.52 GB | POPULATED (Usable) | S002_PSG_df.csv, S003_PSG_df.csv, S004_PSG_df.csv... |
| `data_64Hz/` | 100 | 13.14 GB | POPULATED (Usable) | S002_whole_df.csv, S003_whole_df.csv, S004_whole_df.csv... |

### Usability Assessment & Folder Selection Decision

- **`data_64Hz` Analysis:** Contains **100 subject files** (~13.8 GB total). Each file contains wearable sensor streams (Empatica E4: BVP, 3-axis ACC, EDA, TEMP, HR, IBI) matched with ground-truth sleep stages (`Sleep_Stage`).
- **Recommendation for Wearable Sleep Staging Feasibility:** `data_64Hz` is **PRIMARY and FULLY USABLE**. It contains all targeted wearable modalities without the massive storage/compute overhead of the 100 GB clinical PSG signals.
- **`data_100Hz` Analysis:** Contains 100 files (~100.52 GB). Contains clinical Polysomnography (EEG, EOG, EMG, ECG, respiratory bands) alongside resampled wearable signals.

## 2. Integrity & Checksum Verification

- **Checksum File:** `SHA256SUMS.txt` (203 entries)
- **Verified Matches:** 203
- **Mismatches Detected:** 0
- **Missing Files:** 0

## 3. Signal Modalities and Sampling Rates

### Wearable Signals (`data_64Hz`)
- **Sample File:** `S002_whole_df.csv`
- **Observed Sampling Rate:** 64.0 Hz (dt = 0.015625 s)
- **Channels Available:** TIMESTAMP, BVP, ACC_X, ACC_Y, ACC_Z, TEMP, EDA, HR, IBI, Sleep_Stage, Obstructive_Apnea, Central_Apnea, Hypopnea, Multiple_Events
- **Sleep Stage Sample Counts (first 2000 rows):** {'P': 2000}

### Clinical PSG Signals (`data_100Hz`)
- **Sample File:** `S002_PSG_df.csv`
- **Observed Sampling Rate:** 100.0 Hz
- **Channels Available:** TIMESTAMP, C4-M1, F4-M1, O2-M1, Fp1-O2, T3 - CZ, CZ - T4, CHIN, E1, E2, ECG, LAT, RAT, SNORE, PTAF ...

## 4. Participant Demographics & Cohort Profile

- **Total Recruited Subjects:** 100
- **Age Distribution:** Mean 56.2 years (Range: 21.2 - 86.9)
- **Gender Distribution:** {'F': 55, 'M': 45}
- **BMI Distribution:** Mean 33.7 kg/m² (Range: 18.0 - 72.0)
- **Apnea Severity (AHI):** Normal (<5): 26, Mild (5-15): 25, Moderate (15-30): 24, Severe (>=30): 25
