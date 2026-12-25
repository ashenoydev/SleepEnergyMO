# Architectural and Pipeline Decisions

## DEC-001: Missing Root Specification File
- **Date:** 2026-10-08
- **Context:** The project instructions noted: "If `SPEC_energy_aware_sleep_fs.md` exists in the repo root, read it for detail; THIS prompt overrides it on scope and paths. If missing, note it in `docs/decisions.md` and continue."
- **Decision:** File `SPEC_energy_aware_sleep_fs.md` was not found in the repository root. All design parameters, scope, and paths are governed directly by the project prompt and configuration files.

## DEC-002: Dual Path Structure Assumption
- **Date:** 2026-10-08
- **Context:** User environment contains both `/home/shenoy/Syncthing` (`~/Syncthing`) and `/data/shenoy_workspace/Syncthing`. Inspection showed `Heavy_Data/SleepEnergyMO/dreamt` exists on `/data/shenoy_workspace/Syncthing`, but not under `/home/shenoy/Syncthing`.
- **Decision:** Default `.env` is configured to point to `/data/shenoy_workspace/Syncthing` tree for Code, Heavy_Data, and Light_Outputs, with local scratch at `/home/shenoy/scratch/SleepEnergyMO`. Raised in Section 0 confirmation checklist for user verification.

## DEC-003: Model Architecture for Feasibility Study
- **Date:** 2026-10-08
- **Context:** Search loop requires fast evaluations across hundreds/thousands of candidate subsets.
- **Decision:** LightGBM on CPU is selected as the primary classifier for feature selection and CV evaluation. PyTorch resumable trainer is provided and tested as a fault-tolerant deep learning template for future baselines.

## DEC-004: Atomic Writes and Checkpoint Rotation
- **Date:** 2026-10-08
- **Context:** Unplanned interruptions, power loss, or SSH drops must not corrupt data or state.
- **Decision:** All critical state files and files > 10MB write to `.partial` temp files in `SCRATCH_DIR`, perform explicit `flush()` and `os.fsync()`, then atomically rename via `os.replace`. Checkpoint manager retains last 2 rotating checkpoints with automatic fallback if the latest is corrupt.

## DEC-005: 3-Class Primary Sleep Staging Task Formulation
- **Date:** 2026-10-08
- **Context:** Quality control audit of the 100-subject DREAMT dataset revealed severe class sparsity for deep sleep (N3): only 2,704 epochs (3.37% of 80,147 valid sleep epochs) across the cohort, with only 34/100 subjects exhibiting $\ge 10$ epochs of N3 and only 26/100 exhibiting $\ge 30$ epochs.
- **Decision:** Adopt 3-class sleep staging (Wake, NREM [combining N1, N2, N3], and REM) as the primary evaluation and multi-objective optimization task. Retain 4-class (Wake, Light, Deep, REM) and 5-class (Wake, N1, N2, N3, REM) as secondary benchmarks.
- **Justification & Methodology:** This formulation decision was made strictly from cohort descriptive class counts and clinical cohort characteristics prior to training any predictive models, preventing outcome-dependent post-hoc reframing or target leakage.

## DEC-006: Random Matched-Energy Baseline Implementation Fix
- **Date:** 2026-10-08
- **Context:** In initial baseline runs, random subset generation used uniform Bernoulli masks capped below budget without explicit lower bound enforcement, resulting in significant budget underspend (e.g. 10% budget target 28.18 had achieved mean energy 4.98, and 25% target 70.44 had achieved 30.98).
- **Decision:** Implement rejection sampling drawing random feature subsets of varying size $k$ until total achieved energy is strictly within $\pm 10\%$ tolerance of the matched target budget ($[0.90 \times B, 1.10 \times B]$).
- **Scope & Plan Impact:** Baseline implementation fix only. No changes to feature definitions, classification models, or the analysis plan. Random baselines re-run in isolation across all 5 outer folds; greedy and mRMR results remain unchanged.

