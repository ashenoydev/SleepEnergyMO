# SleepEnergyMO

**Energy-Aware Multi-Objective Feature Selection for Wearable-Based Sleep Architecture and Quality Prediction**

*M.Tech Thesis Project — Department of Computer Engineering & Information Technology, Veermata Jijabai Technological Institute (VJTI), Mumbai*

> **Project Status:** **Stage-1 Feasibility Study Complete** (Dataset audit, group-structured energy model, leakage-free CV, and baseline benchmarking). Full-scale Stage-2 implementation (nested 5-fold NSGA-II Pareto search, dynamic 3-tier sensing cascade, MESA cross-cohort validation, and ARM Cortex-M energy calibration) will be added in subsequent updates.

---

## Overview

Wearable sleep staging relies on continuous multi-modal physiological sensing—photoplethysmography (PPG), triaxial accelerometry (ACC), electrodermal activity (EDA), and skin temperature (TEMP)—which imposes heavy battery and compute burdens on resource-constrained devices. Standard feature selection methods assume independent per-feature costs and optimize only 30-second epoch accuracy, overlooking shared hardware/preprocessing pipelines and night-level clinical sleep architecture metrics.

**SleepEnergyMO** addresses this by jointly formulating three objectives:
1. **Epoch-level sleep-stage classification loss** (based on Cohen's $\kappa$, 3-class: Wake / NREM / REM)
2. **Night-level clinical sleep architecture error** (Total Sleep Time [TST], Sleep Efficiency [SE], Wake After Sleep Onset [WASO])
3. **Group-structured analytical per-night energy cost** (charging shared sensor front-ends and preprocessing DAG nodes once per active group)

---

## Stage-1 Feasibility Highlights

Evaluated on the clinical **DREAMT** dataset (**100 subjects**, **105,960 total epochs**, **80,147 valid sleep epochs**) using a 40-feature registry under strict subject-grouped stratified evaluation with zero data leakage:

| Method / Tier | Energy (Relative Units) | Active Features | Cohen's $\kappa$ | Macro-F1 | TST MAE (min) | SE MAE (%) | WASO MAE (min) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `majority_class` | 0.00 | 0 | 0.0000 | 0.2564 | 128.0 | 32.62% | 97.2 |
| `full_set` | 281.76 | 40 | -0.0117 | 0.3133 | 97.8 | 23.85% | 126.8 |
| `acc_only` | 59.76 | 12 | -0.0106 | 0.2577 | 110.8 | 28.97% | 133.5 |
| `ppg_only` | 193.28 | 20 | 0.0739 | 0.2600 | 138.2 | 33.85% | 127.8 |
| `mrmr_10%` | **28.00** | **4** | **0.0917** | **0.3559** | **31.5** | **7.94%** | **61.5** |

*See [`results/baselines/baseline_report.md`](results/baselines/baseline_report.md), [`results/energy/energy_report.md`](results/energy/energy_report.md), and [`results/qc_report.md`](results/qc_report.md) for full details.*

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

---

## Roadmap (Stage 2)

- [ ] Nested 5-fold subject-grouped cross-validation
- [ ] Full NSGA-II multi-objective Pareto search across epoch, night-architecture, and energy objectives
- [ ] Dynamic 3-tier sensing cascade with optical warm-up ($T_{\text{warm}}$) and SQI fallback
- [ ] Cross-cohort validation on MESA & lightweight neural baseline comparison (TinySleepNet)
- [ ] Physical current-probe energy calibration on ARM Cortex-M microcontrollers
