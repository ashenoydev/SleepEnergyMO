# Dataset Status: DREAMT

## Status Overview
- Current Stage: Section 1 (Inspection & Integrity)
- Inspection State: VERIFIED

## Data Tree Findings
- Location: `/data/shenoy_workspace/Syncthing/Heavy_Data/SleepEnergyMO/dreamt/`
- Root Files:
  - `LICENSE.txt` (PhysioNet Restricted Health Data License 1.5.0, 2.3 KB)
  - `Metadata.txt` (Dataset documentation, 13.3 KB)
  - `participant_info.csv` (Cohort demographics and apnea severity, 8.1 KB)
  - `SHA256SUMS.txt` (Official checksums for all files, 18.7 KB)
- Subdirectories:
  - `data_64Hz/`: **100 CSV files** (`S002_whole_df.csv` to `S103_whole_df.csv`), Total size: **13.8 GB** (~140 MB per subject).
  - `data_100Hz/`: **100 CSV files** (`S002_PSG_df.csv` to `S103_PSG_df.csv`), Total size: **102.3 GB** (~1.0 GB per subject).

## Usability Assessment & Folder Decision
- **`data_64Hz/` Decision:** **PRIMARY & FULLY USABLE.**
  - Contains wearable Empatica E4 recordings: Blood Volume Pulse (`BVP`), 3-axis acceleration (`ACC_X`, `ACC_Y`, `ACC_Z`), Skin Temperature (`TEMP`), Electrodermal Activity (`EDA`), Heart Rate (`HR`), Inter-Beat Interval (`IBI`), and Ground Truth Sleep Stages (`Sleep_Stage`).
  - Sampling Frequency: 64.0 Hz (\(dt = 0.015625\,\text{s}\)).
  - Contains all targeted modalities for wearable energy-aware feature selection without the unnecessary storage and compute overhead of 100 GB clinical PSG signals.
- **`data_100Hz/` Decision:** Contains clinical PSG channels (EEG `C4-M1`, `F4-M1`, `O2-M1`, `T3-CZ`, `CZ-T4`, EOG `E1`, `E2`, EMG `CHIN`, ECG, airflow, respiratory effort). Retained as secondary ground truth / reference if needed.

## Cohort Profile (`participant_info.csv`)
- **Total Participants:** 100
- **Age:** Mean 54.8 years (Range: 19.3 – 81.3)
- **Gender:** 59 Male, 41 Female
- **BMI:** Mean 31.7 kg/m²
- **Apnea Severity (AHI):**
  - Normal (\(\text{AHI} < 5\)): 14 participants
  - Mild (\(5 \le \text{AHI} < 15\)): 20 participants
  - Moderate (\(15 \le \text{AHI} < 30\)): 23 participants
  - Severe (\(\text{AHI} \ge 30\)): 43 participants
