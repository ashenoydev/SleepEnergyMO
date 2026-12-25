# SleepEnergyMO: Analysis Plan

STATUS: APPROVED

> [!IMPORTANT]
> This document is a DRAFT generated from empirical timing benchmarks.
> Before beginning Section 4 (Search), the user must review and approve this document,
> update the status header to `STATUS: APPROVED`, and create git tag `analysis-plan-v1`.

## 1. Empirical Timing Benchmarks

- **Feature Extraction Duration:** 0.0153 s/epoch (~13.7 s/subject)
- **Single Fitness Evaluation Duration:** 0.1326 s/eval (subsampled LightGBM)
- **Recommended Inner Subsample Fraction:** 0.33
- **Proposed Population Size:** 40
- **Proposed Generations per Fold:** 50
- **Estimated Search Runtime (5 Folds):** ~2.2 - 2.8 hours (within 3.0 h budget guard)

## 2. Experimental Task Formulation & Primary Metrics

### Primary Staging Task: 3-Class (Wake / NREM / REM)
- **Classes:** Wake (0), NREM (combining N1, N2, N3 into class 1), REM (class 2).
- **Primary Performance Metric:** Cohen's Kappa (chance-adjusted agreement).

### Clinical and Methodological Rationale (Pre-Modeling):
- **Extreme N3 Sparsity in Clinical Cohort:** In the audited DREAMT cohort, N3 (slow-wave sleep) represents only 3.37% of total valid epochs (2,704 / 80,147 epochs across 100 subjects). Crucially, only 34/100 subjects exhibit at least 10 epochs of N3, and only 26/100 exhibit at least 30 epochs, with a cohort median per-subject N3 proportion of only 1.7%.
- **Clinical Cohort Profile:** As documented in participant demographics, the DREAMT population has severe clinical comorbidities (mean AHI 23.4, mean BMI 33.7 kg/m², mean age 56.2 years) known to cause profound slow-wave sleep fragmentation and suppression.
- **Stability of Multi-Objective Optimization:** In a 4-class or 5-class setting, optimizing chance-adjusted metrics (Kappa/Macro-F1) on a class that is virtually absent in over half the subjects produces severe scoring instability and fold-to-fold variance.
- **Autonomic Signal Physiological Resolution:** Non-invasive wrist biosignals (PPG, ACC, EDA, TEMP) measure sympathetic vs parasympathetic autonomic tone and physical motion. Parasympathetic dominance distinctly demarcates NREM from Wake (motion/sympathetic) and REM (sympathetic surges/atonia), providing high physiological signal validity.
- **Stratified Grouped Outer Folds:** 5-fold outer cross-validation will group strictly by `subject_id` (zero subject leakage) and stratify across folds using subject-level stage distribution and apnea severity (AHI).

### Secondary Benchmarking Tasks:
- **Secondary Task 1 (4-Class):** Wake, Light (N1+N2), Deep (N3), REM.
- **Secondary Task 2 (5-Class):** Wake, N1, N2, N3, REM.
- **Secondary Metrics:** Macro-F1, Per-class F1, Multi-class Confusion Matrices.
- **Night-Level Metrics:** Total Sleep Time (TST), Sleep Efficiency (SE), Sleep Onset Latency (SOL), Wake After Sleep Onset (WASO) with identical definitions applied to predictions and ground truth.

## 3. Matched-Energy Comparison Budgets

Evaluations will be benchmarked at 4 pre-set energy tiers relative to the full feature set estimated energy \(E_{\text{full}} = 281.76\):
1. **10% Budget:** 28.18 relative units (Ultra-low power / ACC-only equivalent)
2. **25% Budget:** 70.44 relative units (Low power / ACC + selective PPG/TEMP)
3. **50% Budget:** 140.88 relative units (Medium power / Balanced multimodal)
4. **75% Budget:** 211.32 relative units (High power / Comprehensive wearable subset)

## 4. Multi-Objective Feature Selection Settings

- **Algorithm:** Binary-Mask NSGA-II (`pymoo`).
- **Objectives:** \([1 - \kappa_{\text{inner}}, E_{\text{night}}]\).
- **Search Space:** 40 binary mask variables corresponding to registry features.
- **Population Size:** 40 (derived from empirical timing benchmark of 0.1326 s/eval)
- **Generations:** 50
- **Search Seeds:** 1 (fixed seed 42).
- **Inner CV:** 3-fold subject-grouped CV with 0.33 subsampling fraction.
- **Hypervolume Reference Point:** \([1.0, 338.11]\) (\(1.2 \times E_{\text{full}} = 1.2 \times 281.76 = 338.11\)).
- **Knee Point Selection:** Maximum perpendicular distance from the line joining extreme Pareto front endpoints.

## 5. Baselines for Comparison

1. **Full Feature Set:** All 40 features (\(E = 281.76\)).
2. **ACC-Only Baseline:** Accelerometer features only (minimum sensing power).
3. **PPG-Only Baseline:** PPG features only.
4. **Majority Class Predictor:** Uninformed baseline.
5. **Random Subsets:** Random masks matched at equivalent energy budgets.
6. **mRMR (Minimum Redundancy Maximum Relevance):** Univariate relevance penalized by pairwise correlation.
7. **Cost-Aware Greedy:** Marginal kappa gain divided by marginal estimated energy cost (\(\Delta \kappa / \Delta E\)).

## 6. Pre-Set Numeric Feasibility Criteria (Fixed Now)

| Verdict | Criteria Requirements |
|---|---|
| **GO** | At one or more matched-energy budgets (10%, 25%, 50%, 75%), NSGA-II strictly outperforms both Cost-Aware Greedy and mRMR in Cohen's kappa, with consistent superiority in at least 3 out of 5 outer folds; AND the identified knee subset retains at least 90% of full-set kappa while achieving >= 40% energy reduction. |
| **PARTIAL** | The energy-kappa trade-off is Pareto-superior to individual sensor sets (ACC-only, PPG-only), but NSGA-II does not statistically outperform Cost-Aware Greedy at matched budgets. |
| **NO-GO** | No feature subset achieves >= 40% energy savings without losing > 20% kappa, or Pareto fronts are unstable across outer folds. |

## 7. Statistical Testing & Significance

- **Alpha Level:** 0.05.
- **Hypothesis Testing:** Paired Wilcoxon signed-rank test across test folds.
- **Multiple Comparison Correction:** Holm-Bonferroni step-down correction.
- **Effect Size:** Cliff's delta for hypervolume comparison.
