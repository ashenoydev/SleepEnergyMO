# SleepEnergyMO

**Energy-Aware Multi-Objective Feature Selection for Wearable-Based Sleep Architecture and Quality Prediction**

*M.Tech Thesis Project — Department of Computer Engineering & Information Technology, Veermata Jijabai Technological Institute (VJTI), Mumbai*  
*Author: Adithya Shenoy | Supervisor: Prof. Sandip T. Shingade*

---

## Overview

Wearable consumer and clinical devices offer a non-invasive alternative to in-laboratory Polysomnography (PSG) for longitudinal sleep monitoring via Photoplethysmography (PPG), Triaxial Accelerometry (ACC), Electrodermal Activity (EDA), and Skin Temperature (TEMP). However, continuous multi-modal acquisition, filtering, systolic peak detection, and iterative feature extraction severely drain battery-constrained platforms.

Conventional feature selection assumes independent, additive per-feature costs and optimizes solely for 30-second epoch accuracy. **SleepEnergyMO** addresses three core gaps in wearable sleep staging:
1. **Group-Structured Hardware Reality:** Multiple derived features share underlying sensor front-ends and preprocessing pipelines (e.g., bandpass filtering, systolic peak detection, IBI cleaning). Our analytical energy model charges shared preprocessing nodes **once per active group** rather than per feature.
2. **Epoch Accuracy vs. Night-Level Clinical Architecture:** Optimizing only 30s epoch classification often degrades whole-night clinical metrics—Total Sleep Time (TST), Sleep Efficiency (SE), and Wake After Sleep Onset (WASO).
3. **Methodological Rigor & Leakage Prevention:** Strict subject-grouped stratified cross-validation with zero inter-subject leakage, zero silent zero-imputation (`NaN` retention + explicit SQI masks), and matched-energy budget comparisons.

### Multi-Objective Formulation
The framework jointly minimizes three objectives:
1. **Sleep-Stage Classification Loss** ($1 - \kappa$, based on Cohen's $\kappa$ for 3-class staging: Wake / NREM / REM)
2. **Composite Night-Level Sleep Architecture Error** (TST, SE, and WASO MAE)
3. **Group-Structured Per-Night Energy Consumption** (relative units across sensing, preprocessing, and compute)

---

## System Architecture & Pipeline

### End-to-End Framework Architecture
![System Architecture](report/images/architecture_diagram.png)

### Leakage-Free Validation & Feature Pipeline
![Validation Pipeline](report/images/pipeline.png)

### Dynamic Multi-Tier Sensing Cascade
![Sensing Cascade](report/images/sensing_cascade.png)

---

## Dataset & Feature Registry (DREAMT QC Audit)

* **Cohort:** 100 clinical participants from the **DREAMT** dataset
* **Epochs (30s):** 105,960 total extracted epochs — **80,147 valid sleep epochs (75.6%)**, 25,813 excluded preparation/unscored epochs (24.4%)
* **Data Integrity Policy:** Strict no-silent-imputation (`NaN` preserved when `< 3` valid systolic peaks exist), physiological IBI cleaning (`[300 ms, 2000 ms]`), and per-epoch signal quality flags (`sqi_valid_ppg`, `sqi_valid_acc`, `sqi_valid_eda_temp`, `epoch_valid`)

| Sensor / Domain | Features | Description |
|---|---:|---|
| **PPG (BVP)** | 20 | HR (mean, std), IBI (mean, std, RMSSD, pNN50), Frequency (VLF, LF, HF, LF/HF), Nonlinear (SD1, SD2, ratio, SampEn), SQI (SNR, skewness, kurtosis), Morphology (perfusion index, amplitude mean/std) |
| **ACC (3-Axis)** | 12 | Magnitude (mean, std, max, MAD), ENMO, Activity count, Zero crossings, Tilt (pitch, roll, posture changes), Spectral (dominant freq, spectral entropy) |
| **EDA** | 4 | Mean, Std, Drift slope, Phasic SCR peaks |
| **TEMP** | 3 | Mean, Std, Drift slope |
| **CROSS** | 1 | Motion artifact correlation (`cross_acc_bvp_corr`) |
| **Total** | **40** | Full multi-modal feature registry |

---

## Group-Structured Energy Model

* **Stamp:** `RELATIVE UNITS, NOT mJ` (`ANALYTICAL_ESTIMATE`, 8.0-hour night / 960 epochs)
* **Sub-Additive Shared-Node Savings:** Naive additive summation yields **1,600.80** relative units vs. **281.76** under the shared-DAG model—an **82.4% reduction** from deduplicating shared sensor front-ends and preprocessing nodes.

| Subset | Active Features | Active Sensors | Sensing | Preprocessing | Compute | Total Energy | % of Full |
|---|---:|---|---:|---:|---:|---:|---:|
| **Full Feature Set** | 40 | ACC, EDA, PPG, TEMP | 12.00 | 105.60 | 163.20 | **281.76** | 100.0% |
| **PPG-Only** | 20 | PPG | 8.00 | 57.60 | 126.72 | **193.28** | 68.6% |
| **ACC-Only** | 12 | ACC | 1.20 | 28.80 | 28.80 | **59.76** | 21.2% |
| **EDA-Only** | 4 | EDA | 2.40 | 14.40 | 3.84 | **21.60** | 7.7% |
| **TEMP-Only** | 3 | TEMP | 0.40 | 4.80 | 2.88 | **9.04** | 3.2% |

### Energy Sensitivity & Trade-Off Analysis

Monte Carlo perturbation (±35% log-uniform across 200 draws) confirms ranking stability with a mean Spearman rank correlation of **$\rho = 0.9822$** (min $\rho = 0.9543$, 95th percentile $\rho = 0.9963$).

| Energy vs. Performance Trade-Off | Monte Carlo Parameter Sensitivity |
|---|---|
| ![Energy Trade-off](report/images/energy_tradeoff.png) | ![Sensitivity Analysis](results/figures/fig5_sensitivity.png) |

---

## Baseline Benchmark Results

Evaluated on 3-class sleep staging (`Wake`, `NREM [N1+N2+N3]`, `REM`) under strict subject-grouped stratified evaluation with zero data leakage:

| Method / Budget Tier | Mean Energy | Active Feats | Cohen's $\kappa$ | Macro-F1 | TST MAE (min) | SE MAE (%) | WASO MAE (min) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `majority_class` | 0.00 | 0 | 0.0000 | 0.2564 | 128.0 | 32.62% | 97.2 |
| `full_set` | 281.76 | 40 | -0.0117 | 0.3133 | 97.8 | 23.85% | 126.8 |
| `acc_only` | 59.76 | 12 | -0.0106 | 0.2577 | 110.8 | 28.97% | 133.5 |
| `ppg_only` | 193.28 | 20 | 0.0739 | 0.2600 | 138.2 | 33.85% | 127.8 |
| `random_10%` | 25.68 | 2 | 0.0542 | 0.2721 | 101.2 | 26.23% | 127.0 |
| **`mrmr_10%`** | **28.00** | **4** | **0.0917** | **0.3559** | **31.5** | **7.94%** | **61.5** |
| `greedy_10%` | 21.44 | 3 | 0.0685 | 0.2352 | 51.0 | 13.53% | 76.8 |
| `random_25%` | 68.48 | 2 | 0.1631 | 0.3656 | 60.2 | 15.75% | 68.5 |
| `mrmr_25%` | 70.40 | 4 | 0.1163 | 0.3236 | 110.8 | 27.01% | 133.8 |
| `greedy_25%` | 70.40 | 4 | 0.0979 | 0.2796 | 44.8 | 11.70% | 70.8 |
| `random_50%` | 148.40 | 8 | 0.1053 | 0.3301 | 144.0 | 35.77% | 165.5 |
| `mrmr_50%` | 140.16 | 23 | 0.1445 | 0.4028 | 80.0 | 20.01% | 103.0 |
| `greedy_50%` | 134.88 | 29 | -0.0051 | 0.2845 | 144.0 | 35.96% | 171.2 |
| `random_75%` | 190.56 | 20 | 0.0063 | 0.2672 | 205.2 | 51.50% | 191.2 |
| `mrmr_75%` | 196.80 | 25 | 0.0889 | 0.3711 | 103.8 | 25.74% | 131.0 |
| `greedy_75%` | 204.00 | 34 | 0.0031 | 0.2959 | 130.8 | 32.58% | 157.8 |

> **Key Feasibility Takeaway:** Performance is non-monotonic—the full 40-feature set (`281.76` energy) suffered from collinear redundancy ($\kappa = -0.0117$, TST MAE = `97.8 min`), whereas `mrmr_10%` (4 features, `28.00` energy) achieved positive agreement ($\kappa = 0.0917$) and reduced TST error to `31.5 min`.

Detailed reports: [`results/baselines/baseline_report.md`](results/baselines/baseline_report.md) · [`results/energy/energy_report.md`](results/energy/energy_report.md) · [`results/qc_report.md`](results/qc_report.md)

---

## Repository Structure

```text
SleepEnergyMO/
├── main.py                  # Pipeline CLI entry point
├── pyproject.toml           # Package configuration & dependencies (sleepmo)
├── PROGRESS.md              # Stage-by-stage verification tracker
├── configs/                 # Experiment, feature registry, and energy YAML configs
├── docs/                    # Decisions, claims ledger, analysis plan, and data audits
├── scripts/                 # Dataset inspection and baseline helper scripts
├── src/sleepmo/             # Core library (io, features, energy, cv, models, search, report, utils)
├── tests/                   # Unit and regression tests
├── results/                 # Stage-1 feasibility outputs (QC audit, energy audit, baselines, figures)
├── report/                  # M.Tech Stage-1 LaTeX report sources and diagram scripts
└── website/                 # Static project report website
```

---

## Quickstart

### 1. Install Dependencies
```bash
pip install -e .
cp .env.example .env  # Configure local DATA_DIR, OUTPUT_DIR, and SCRATCH_DIR
```

### 2. Run Tests
```bash
pytest
```

### 3. Run Pipeline Stages
```bash
python3 main.py --config configs/experiment/feasibility.yaml --stage <stage>
```
Available stages: `inspect`, `ingest`, `features`, `benchmark`, `energy`, `baselines`, `search`, `report`, `all`.
