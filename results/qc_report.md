# DREAMT Feature Extraction Quality Control (QC) & Audit Report

**Generated:** 2026-10-08 17:07:32
**Cohort Analyzed:** 100 subjects
**Total Extracted Epochs (30s):** 105,960
**Valid Sleep Epochs (Labels 0..4):** 80,147 (75.6%)
**Excluded Epochs (Preparation P, Unscored):** 25,813 (24.4%)

---

## 1. Feature Universe & Modality Breakdown

Total Registered Features: **40** across 4 physical sensors and 1 cross-sensor category.

| Sensor | Feature Count | Features |
|---|---|---|
| **PPG (BVP)** | 20 | HR (mean, std), IBI (mean, std, RMSSD, pNN50), Frequency (VLF, LF, HF, LF/HF), Nonlinear (SD1, SD2, ratio, SampEn), SQI (SNR, skewness, kurtosis), Morphology (perfusion index, amplitude mean/std) |
| **ACC (3-Axis)** | 12 | Magnitude (mean, std, max, MAD), ENMO, Activity count, Zero crossings, Tilt (pitch, roll, posture changes), Spectral (dominant freq, spectral entropy) |
| **EDA** | 4 | Mean, Std, Drift slope, Phasic SCR peaks |
| **TEMP** | 3 | Mean, Std, Drift slope |
| **CROSS** | 1 | Motion artifact correlation (`cross_acc_bvp_corr`) |

---

## 2. Missingness, Imputation & Low-SQI Audit

### Imputation Rules & Policies (Strict No-Silent-Imputation):
- **NaN Retention Policy:** No silent zero-filling. Missing or computationally undefined values (`NaN`/`Inf`) are strictly preserved as `NaN` and audited explicitly rather than masked with zeros.
- **Fallback Rule FB-01 (PPG PRV):** When fewer than 3 valid systolic peaks or cleaned IBIs are detected in a 30s epoch (e.g. during sensor detachment or severe motion artifact), interval variability features (`ppg_hr_mean`, `ppg_hr_std`, `ppg_ibi_mean`, `ppg_ibi_std`, `ppg_rmssd`, `ppg_pnn50`, `ppg_vlf_power`, `ppg_lf_power`, `ppg_hf_power`, `ppg_lf_hf_ratio`, `ppg_sd1`, `ppg_sd2`, `ppg_sd_ratio`, `ppg_sample_entropy`, `ppg_perfusion_index`, `ppg_amplitude_mean`, `ppg_amplitude_std`) cannot be mathematically evaluated. They are explicitly assigned `NaN` and flagged with `sqi_valid_ppg = False`. The boolean validity mask records the invalidity, and LightGBM's native missing value handling is used downstream.
- **Physiological IBI Cleaning:** Raw peak intervals are cleaned to the human physiological window [300 ms, 2000 ms] (30–200 bpm) with outlier jump rejection (>50% median deviation). The fraction of rejected IBIs is tracked per epoch.
- **Signal Validity Masks Provided:** Every epoch includes explicit booleans: `sqi_valid_ppg`, `sqi_valid_acc`, `sqi_valid_eda_temp`, and composite `epoch_valid`.

### Per-Feature Validity Audit Table

| Feature | Group | Sensor | % Valid (All 105,960) | % Valid (Sleep Epochs) | % Flagged Low-SQI | % Unavailable (Window) |
|---|---|---|---|---|---|---|
| `ppg_skewness` | sqi | PPG | 100.00% | 100.00% | 0.02% | 0.00% |
| `ppg_kurtosis` | sqi | PPG | 100.00% | 100.00% | 0.02% | 0.00% |
| `ppg_snr` | sqi | PPG | 100.00% | 100.00% | 0.02% | 0.00% |
| `ppg_hr_mean` | time_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_hr_std` | time_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_ibi_mean` | time_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_ibi_std` | time_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_rmssd` | time_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_pnn50` | time_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_sd1` | nonlinear | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_sd2` | nonlinear | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_sd_ratio` | nonlinear | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_sample_entropy` | nonlinear | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_vlf_power` | frequency_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_lf_power` | frequency_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_hf_power` | frequency_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_lf_hf_ratio` | frequency_domain | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_amplitude_mean` | morphology | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_amplitude_std` | morphology | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `ppg_perfusion_index` | morphology | PPG | 99.98% | 99.98% | 0.02% | 0.00% |
| `acc_mag_mean` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_mag_std` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_mag_max` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_mag_mad` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_enmo_mean` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_activity_count` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_zero_crossings` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_pitch_mean` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_roll_mean` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_posture_changes` | time_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_dominant_freq` | frequency_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `acc_spectral_entropy` | frequency_domain | ACC | 100.00% | 100.00% | 0.00% | 0.00% |
| `eda_mean` | time_domain | EDA | 100.00% | 100.00% | 0.00% | 0.00% |
| `eda_std` | time_domain | EDA | 100.00% | 100.00% | 0.00% | 0.00% |
| `eda_slope` | time_domain | EDA | 100.00% | 100.00% | 0.00% | 0.00% |
| `eda_scr_peaks` | time_domain | EDA | 100.00% | 100.00% | 0.00% | 0.00% |
| `temp_mean` | time_domain | TEMP | 100.00% | 100.00% | 0.00% | 0.00% |
| `temp_std` | time_domain | TEMP | 100.00% | 100.00% | 0.00% | 0.00% |
| `temp_slope` | time_domain | TEMP | 100.00% | 100.00% | 0.00% | 0.00% |
| `cross_acc_bvp_corr` | time_domain | CROSS | 100.00% | 100.00% | 0.02% | 0.00% |

### Audit Note on Numerical Validity vs. Low-SQI:
- **Strict NaN Implementation for Low-SQI:** Low-SQI epochs with $\text{SNR} < 0.0$ dB or $< 3$ valid systolic peaks have all interval-derived PRV features explicitly set to `NaN` rather than zero-filled.
- **Cohort Low-SQI Counts:** Exactly 21 epochs (0.020%) across all 105,960 recorded epochs, and 19 epochs (0.024%) within the 80,147 valid sleep epochs, are flagged low-SQI. Consequently, true numerical validity for interval PRV features is 99.98% (105,939/105,960) cohort-wide and 99.98% (80,128/80,147) in sleep epochs.
- **Non-Interval Features:** Waveform SQI metrics (`ppg_snr`, `ppg_skewness`, `ppg_kurtosis`) and all ACC/EDA/TEMP features remain 100.00% numerically valid.

---

## 3. Signal Quality Index (SQI) Distribution & Thresholds

### Mathematical Definition of PPG SNR:
$$\text{SNR}_{\text{PPG}} = 10 \log_{10} \left( \frac{\sum_{f \in [0.5, 3.5\,\text{Hz}]} P(f)}{\sum_{f > 4.0\,\text{Hz}} P(f) + \epsilon} \right)$$
- **Cardiac Band:** 0.5 – 3.5 Hz (30 – 210 bpm).
- **SQI Pass Threshold:** >= 0.0 dB.

### SNR Percentile Distribution (Valid Epochs):
- **Minimum:** -8.42 dB
- **5th Percentile:** 16.55 dB
- **25th Percentile:** 21.45 dB
- **Median (50th):** 25.13 dB
- **75th Percentile:** 28.71 dB
- **95th Percentile:** 33.04 dB
- **Maximum:** 46.90 dB
- **Epochs Below SQI Threshold (< 0.0 dB):** 0.02%

### Per-Subject Median RMSSD Distribution (Valid Epochs):
- **Minimum:** 20.7 ms
- **5th Percentile:** 28.9 ms
- **25th Percentile:** 47.9 ms
- **Median (50th):** 80.0 ms
- **75th Percentile:** 168.8 ms
- **95th Percentile:** 274.5 ms
- **Maximum:** 304.7 ms
- **Mean ± SD:** 109.7 ± 78.5 ms
- **Factual Observation & Artifact Limitation:** Per-subject median RMSSD spans a wide distribution (25th percentile: 47.9 ms, median: 80.0 ms, 75th percentile: 168.8 ms, 95th percentile: 274.5 ms, max: 304.7 ms). Per-epoch RMSSD is systematically elevated in Wake (mean 152.4 ms, median 140.3 ms) compared to N3 deep sleep (mean 99.8 ms, median 68.9 ms). This elevation during wakefulness is consistent with residual motion-induced wrist-PPG peak detection jitter and physical movement artifacts rather than pure parasympathetic cardiovagal modulation. This represents an inherent limitation of wrist photoplethysmography compared to chest ECG Holter monitoring. Feature definitions remain unmodified.

### Fraction of Inter-Beat Intervals (IBIs) Removed by Cleaning:
- **Cohort Mean Removal Rate:** 4.61% of raw detected intervals
- **Cohort Median Removal Rate:** 0.00%
- **Per-Subject Median Removal Distribution:** Min 0.00%, 25th 0.00%, Median 0.00%, 75th 3.72%, Max 21.88%
- **Cleaning Rationale:** Filters non-physiological intervals (< 300 ms or > 2000 ms) and ectopic beat jump artifacts prior to PRV calculation.

---

## 4. Feature Correlation Matrix Summary (|r| > 0.95)

The following feature pairs exhibit strong collinearity (\(|r| \ge 0.95\)), making them prime targets for redundancy elimination by multi-objective search:

| Feature 1 | Feature 2 | Absolute Correlation (|r|) |
|---|---|---|
| `ppg_rmssd` | `ppg_sd1` | 1.0000 |
| `ppg_ibi_std` | `ppg_sd2` | 0.9608 |

---

## 5. Per-Stage Feature Distributions

Mean ± Standard Deviation of key wearable features across sleep stages:

| Sleep Stage | Heart Rate (bpm) | RMSSD (ms) | ACC Mag (g/64) | Skin Temp (°C) |
|---|---|---|---|---|
| **Wake (0)** | 74.6 ± 17.4 | 152.4 ± 101.8 | 64.3 ± 1.2 | 33.49 ± 2.32 |
| **N1 (1)** | 70.0 ± 15.5 | 144.4 ± 110.7 | 64.2 ± 1.0 | 33.89 ± 2.20 |
| **N2 (2)** | 68.5 ± 15.5 | 109.3 ± 97.7 | 64.2 ± 1.1 | 33.97 ± 2.27 |
| **N3 (3)** | 64.1 ± 17.5 | 99.8 ± 93.3 | 64.3 ± 0.9 | 33.77 ± 2.62 |
| **REM (4)** | 68.5 ± 14.6 | 103.3 ± 89.0 | 64.3 ± 1.0 | 33.96 ± 2.34 |

---

## 6. Class Imbalance & Deep / REM Sleep Distribution

- Overall Valid Epoch Counts: Wake: 20,126, N1: 8,832, N2: 40,077, N3: 2,704 (3.37%), REM: 8,408.

### Cohort Representation by Sleep Stage:
Number of subjects with at least 10, 30, and 100 epochs of each sleep stage:

| Stage | Subjects with >= 10 Epochs | Subjects with >= 30 Epochs | Subjects with >= 100 Epochs |
|---|---|---|---|
| Wake (0) | 99 / 100 | 98 / 100 | 75 / 100 |
| N1 (1) | 100 / 100 | 89 / 100 | 35 / 100 |
| N2 (2) | 100 / 100 | 100 / 100 | 98 / 100 |
| N3 (3) | 34 / 100 | 26 / 100 | 11 / 100 |
| REM (4) | 86 / 100 | 80 / 100 | 38 / 100 |

### Per-Subject Proportion Quartiles:
- **N3 Proportion:** Min 0.0%, 25th 0.0%, Median 0.1%, 75th 3.9%, Max 21.7%
- **REM Proportion:** Min 0.0%, 25th 5.0%, Median 9.8%, 75th 15.2%, Max 27.3%


---

## 7. Preparation Stage (P) Analysis & Temporal Contiguity

- **Definition of P Stage:** Clinical preparation period prior to polysomnography data collection start while the participant is fitted with electrodes and sensors (documented in `Metadata.txt` lines 187-188).
- **Temporal Placement & Contiguity:** Verified dynamically across all 100 subjects exhibiting preparation epochs: 100.0% (100/100) show strictly unbroken, contiguous preparation sequences starting at epoch index 0 (recording onset) until lights-off / PSG sync point.
- **Total Preparation Epochs:** 25,751 (24.30% of total recorded epochs across the cohort).
- **Exclusion Rationale:** Represents non-sleep pre-study preparation before lights-off. Excluding these contiguous initial epochs leaves genuine overnight sleep monitoring intact.
- **Wake After Lights-Off:** Genuine nocturnal wakefulness during the sleep opportunity is coded as `W` (0) and is 100% retained (20,126 epochs = 25.11% of valid recording time).

## 8. Causality & Lag/Lead Context Verification

- **Epoch Isolation:** All features are extracted strictly from within the 30-second window (1,920 samples).
- **Zero Future Lookahead:** Verified by `test_causality_no_future_lookahead`; modifying future samples has zero effect on past/current epoch features.
- **No Context Across Gaps:** Because no inter-epoch auto-regressive context or cross-epoch smoothing is applied, no context crosses excluded gaps.

---

## 9. External Cohort Datasets (MESA)

- **MESA Dataset Status:** MESA features have **NOT** been extracted. The pipeline is strictly configured for the DREAMT Empatica E4 cohort. Cross-cohort MESA evaluation is reserved for future work (`docs/future_work.md`).

---

## 10. Complete Per-Subject Ingestion & Exclusion Table

| Subject ID | Total Epochs | Valid Epochs | Exclusion Rate | Primary Exclusion Reason |
|---|---|---|---|---|
| `S002` | 1,048 | 742 | 29.2% | Pre-sleep preparation (P) |
| `S003` | 1,068 | 828 | 22.5% | Pre-sleep preparation (P) |
| `S004` | 1,032 | 836 | 19.0% | Pre-sleep preparation (P) |
| `S005` | 1,037 | 733 | 29.3% | Pre-sleep preparation (P) |
| `S006` | 1,113 | 842 | 24.3% | Pre-sleep preparation (P) |
| `S007` | 1,024 | 821 | 19.8% | Pre-sleep preparation (P) |
| `S008` | 1,064 | 747 | 29.8% | Pre-sleep preparation (P) |
| `S009` | 1,025 | 807 | 21.3% | Pre-sleep preparation (P) |
| `S010` | 1,129 | 824 | 27.0% | Pre-sleep preparation (P) |
| `S011` | 1,067 | 813 | 23.8% | Pre-sleep preparation (P) |
| `S012` | 1,168 | 855 | 26.8% | Pre-sleep preparation (P) |
| `S013` | 1,070 | 785 | 26.6% | Pre-sleep preparation (P) |
| `S014` | 954 | 796 | 16.6% | Pre-sleep preparation (P) |
| `S015` | 1,236 | 955 | 22.7% | Pre-sleep preparation (P) |
| `S016` | 1,070 | 836 | 21.9% | Pre-sleep preparation (P) |
| `S017` | 1,125 | 827 | 26.5% | Pre-sleep preparation (P) |
| `S018` | 1,053 | 821 | 22.0% | Pre-sleep preparation (P) |
| `S019` | 983 | 720 | 26.8% | Pre-sleep preparation (P) |
| `S020` | 968 | 840 | 13.2% | Pre-sleep preparation (P) |
| `S021` | 1,077 | 796 | 26.1% | Pre-sleep preparation (P) |
| `S022` | 1,103 | 861 | 21.9% | Pre-sleep preparation (P) |
| `S023` | 1,061 | 842 | 20.6% | Pre-sleep preparation (P) |
| `S024` | 1,129 | 819 | 27.5% | Pre-sleep preparation (P) |
| `S025` | 1,037 | 825 | 20.4% | Pre-sleep preparation (P) |
| `S026` | 1,038 | 759 | 26.9% | Pre-sleep preparation (P) |
| `S027` | 1,155 | 811 | 29.8% | Pre-sleep preparation (P) |
| `S028` | 1,146 | 798 | 30.4% | Pre-sleep preparation (P) |
| `S029` | 1,089 | 804 | 26.2% | Pre-sleep preparation (P) |
| `S030` | 1,063 | 842 | 20.8% | Pre-sleep preparation (P) |
| `S031` | 1,119 | 843 | 24.7% | Pre-sleep preparation (P) |
| `S032` | 1,025 | 809 | 21.1% | Pre-sleep preparation (P) |
| `S033` | 1,019 | 798 | 21.7% | Pre-sleep preparation (P) |
| `S034` | 871 | 716 | 17.8% | Pre-sleep preparation (P) |
| `S035` | 1,070 | 711 | 33.6% | Pre-sleep preparation (P) |
| `S036` | 1,234 | 941 | 23.7% | Pre-sleep preparation (P) |
| `S037` | 1,115 | 795 | 28.7% | Pre-sleep preparation (P) |
| `S038` | 1,038 | 786 | 24.3% | Pre-sleep preparation (P) |
| `S039` | 1,029 | 843 | 18.1% | Pre-sleep preparation (P) |
| `S040` | 1,085 | 789 | 27.3% | Pre-sleep preparation (P) |
| `S042` | 1,060 | 773 | 27.1% | Pre-sleep preparation (P) |
| `S043` | 1,078 | 900 | 16.5% | Pre-sleep preparation (P) |
| `S044` | 994 | 844 | 15.1% | Pre-sleep preparation (P) |
| `S045` | 1,001 | 821 | 18.0% | Pre-sleep preparation (P) |
| `S046` | 1,067 | 721 | 32.4% | Pre-sleep preparation (P) |
| `S047` | 1,044 | 730 | 30.1% | Pre-sleep preparation (P) |
| `S048` | 1,096 | 825 | 24.7% | Pre-sleep preparation (P) |
| `S049` | 1,116 | 794 | 28.9% | Pre-sleep preparation (P) |
| `S050` | 951 | 719 | 24.4% | Pre-sleep preparation (P) |
| `S051` | 1,056 | 768 | 27.3% | Pre-sleep preparation (P) |
| `S052` | 1,070 | 858 | 19.8% | Pre-sleep preparation (P) |
| `S053` | 999 | 836 | 16.3% | Pre-sleep preparation (P) |
| `S054` | 1,101 | 799 | 27.4% | Pre-sleep preparation (P) |
| `S055` | 1,016 | 771 | 24.1% | Pre-sleep preparation (P) |
| `S056` | 1,018 | 854 | 16.1% | Pre-sleep preparation (P) |
| `S057` | 1,082 | 761 | 29.7% | Pre-sleep preparation (P) |
| `S058` | 1,050 | 794 | 24.4% | Pre-sleep preparation (P) |
| `S059` | 1,039 | 821 | 21.0% | Pre-sleep preparation (P) |
| `S061` | 1,100 | 850 | 22.7% | Pre-sleep preparation (P) |
| `S062` | 1,049 | 749 | 28.6% | Pre-sleep preparation (P) |
| `S063` | 989 | 727 | 26.5% | Pre-sleep preparation (P) |
| `S064` | 1,125 | 794 | 29.4% | Pre-sleep preparation (P) |
| `S065` | 1,073 | 843 | 21.4% | Pre-sleep preparation (P) |
| `S066` | 1,063 | 758 | 28.7% | Pre-sleep preparation (P) |
| `S067` | 1,077 | 829 | 23.0% | Pre-sleep preparation (P) |
| `S068` | 1,031 | 832 | 19.3% | Pre-sleep preparation (P) |
| `S069` | 1,152 | 860 | 25.3% | Pre-sleep preparation (P) |
| `S070` | 1,119 | 820 | 26.7% | Pre-sleep preparation (P) |
| `S071` | 1,069 | 720 | 32.6% | Pre-sleep preparation (P) |
| `S072` | 1,043 | 732 | 29.8% | Pre-sleep preparation (P) |
| `S073` | 1,067 | 819 | 23.2% | Pre-sleep preparation (P) |
| `S074` | 1,086 | 851 | 21.6% | Pre-sleep preparation (P) |
| `S075` | 1,032 | 728 | 29.5% | Pre-sleep preparation (P) |
| `S076` | 1,035 | 841 | 18.7% | Pre-sleep preparation (P) |
| `S077` | 1,160 | 816 | 29.7% | Pre-sleep preparation (P) |
| `S078` | 1,079 | 840 | 22.2% | Pre-sleep preparation (P) |
| `S079` | 1,073 | 773 | 28.0% | Pre-sleep preparation (P) |
| `S080` | 1,066 | 725 | 32.0% | Pre-sleep preparation (P) |
| `S081` | 953 | 730 | 23.4% | Pre-sleep preparation (P) |
| `S082` | 1,046 | 730 | 30.2% | Pre-sleep preparation (P) |
| `S083` | 967 | 771 | 20.3% | Pre-sleep preparation (P) |
| `S084` | 1,057 | 819 | 22.5% | Pre-sleep preparation (P) |
| `S085` | 1,015 | 743 | 26.8% | Pre-sleep preparation (P) |
| `S086` | 1,067 | 831 | 22.1% | Pre-sleep preparation (P) |
| `S087` | 982 | 719 | 26.8% | Pre-sleep preparation (P) |
| `S088` | 1,110 | 758 | 31.7% | Pre-sleep preparation (P) |
| `S089` | 1,061 | 722 | 32.0% | Pre-sleep preparation (P) |
| `S090` | 1,048 | 779 | 25.7% | Pre-sleep preparation (P) |
| `S091` | 1,088 | 822 | 24.4% | Pre-sleep preparation (P) |
| `S092` | 1,037 | 892 | 14.0% | Pre-sleep preparation (P) |
| `S093` | 1,025 | 788 | 23.1% | Pre-sleep preparation (P) |
| `S094` | 1,057 | 839 | 20.6% | Pre-sleep preparation (P) |
| `S095` | 1,048 | 820 | 21.8% | Pre-sleep preparation (P) |
| `S096` | 1,068 | 828 | 22.5% | Pre-sleep preparation (P) |
| `S097` | 1,002 | 783 | 21.9% | Pre-sleep preparation (P) |
| `S098` | 1,076 | 806 | 25.1% | Pre-sleep preparation (P) |
| `S099` | 991 | 782 | 21.1% | Pre-sleep preparation (P) |
| `S100` | 1,068 | 862 | 19.3% | Pre-sleep preparation (P) |
| `S101` | 1,093 | 806 | 26.3% | Pre-sleep preparation (P) |
| `S102` | 1,023 | 795 | 22.3% | Pre-sleep preparation (P) |
| `S103` | 1,015 | 810 | 20.2% | Pre-sleep preparation (P) |

---

## 11. Upstream Dataset Subject Inventory & Missing Subject IDs

- **Dataset Identifier Protocol Range:** `S001` through `S103` (103 total slots).
- **Cohort Analyzed and Present in Release:** Exactly 100 subjects (`S002` through `S103`), with 100 files in `data_64Hz/` (13.14 GB) and 100 files in `data_100Hz/` (100.52 GB).
- **Missing Subject IDs from Upstream Release:**
  - `S001`
  - `S041`
  - `S060`
- **Metadata Citation & Upstream Verification:**
  - `Metadata.txt` line 3 explicitly states: *'A curated dataset collected from 100 patients using Empatica E4; high resolution physiological signals matched to sleep stage information and sleep apnea events extracted from Polysomnography'*.
  - `participant_info.csv` lists exactly 100 participants (ranging `S002` through `S103`), and `data_64Hz/` contains exactly 100 files matching all 203 entries in `SHA256SUMS.txt`.
- **Root Cause (ASSUMPTION):**
  - It is an ASSUMPTION that subject identifiers `S001`, `S041`, and `S060` were excluded or withheld upstream by the original study investigators during data curation prior to dataset release. Only the statement that the curated dataset consists of 100 patients is documented in `Metadata.txt`.
  - Zero files are missing due to download or pipeline error.
