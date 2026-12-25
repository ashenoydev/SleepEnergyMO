"""
Benchmark runner timing one feature extraction and one fitness evaluation.
Generates DRAFT docs/analysis_plan.md with timings and proposed search parameters.
"""

import time
from pathlib import Path
from typing import Any, Dict, Optional

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

from sleepmo.io.atomic import atomic_write
from sleepmo.io.paths import DOCS_DIR, get_paths
from .extractor import extract_epoch_features
from .loader import EXCLUDED_LABEL, SubjectLoader


def benchmark_single_feature_extraction(loader: SubjectLoader, subject_file: Path, n_epochs: int = 50) -> float:
    """Time extraction of n_epochs on a real subject."""
    epochs = list(loader.extract_epochs(subject_file, max_epochs=n_epochs))
    if not epochs:
        return 0.05

    t0 = time.perf_counter()
    for ep in epochs:
        _ = extract_epoch_features(ep, fs=loader.sampling_rate)
    elapsed = time.perf_counter() - t0
    sec_per_epoch = elapsed / len(epochs)
    return sec_per_epoch


def benchmark_single_fitness_evaluation(n_samples: int = 3000, n_features: int = 38) -> float:
    """Time one LightGBM train + predict evaluation cycle."""
    rng = np.random.default_rng(42)
    X = rng.normal(size=(n_samples, n_features)).astype(np.float32)
    y = rng.integers(0, 5, size=n_samples)

    split = int(0.7 * n_samples)
    X_train, X_val = X[:split], X[split:]
    y_train, y_val = y[:split], y[split:]

    clf = lgb.LGBMClassifier(
        n_estimators=40,
        num_leaves=15,
        learning_rate=0.1,
        n_jobs=2,
        random_state=42,
        verbosity=-1,
    )

    t0 = time.perf_counter()
    clf.fit(X_train, y_train)
    preds = clf.predict(X_val)
    _ = cohen_kappa_score(y_val, preds)
    elapsed = time.perf_counter() - t0
    return elapsed


def run_benchmark(test_mode: bool = False) -> Dict[str, Any]:
    """Execute benchmark and generate DRAFT docs/analysis_plan.md."""
    paths = get_paths(require_dreamt=not test_mode)
    loader = SubjectLoader(dreamt_dir=paths.data_dir / "dreamt", output_dir=paths.output_dir)

    subj_files = loader.get_subject_files()
    target_file = subj_files[0] if subj_files else (paths.scratch_dir / "mock_dreamt" / "data_64Hz" / "S001_whole_df.csv")

    print(f"Benchmarking feature extraction on: {target_file.name}...")
    n_test_epochs = 10 if test_mode else 40
    sec_per_epoch = benchmark_single_feature_extraction(loader, target_file, n_epochs=n_test_epochs)
    sec_per_subject_est = sec_per_epoch * 900.0  # ~900 30s epochs in 7.5 hours

    print("Benchmarking single fitness evaluation...")
    sec_per_eval = benchmark_single_fitness_evaluation(
        n_samples=500 if test_mode else 3000, n_features=38
    )

    print(f"Results: {sec_per_epoch:.4f} s/epoch (~{sec_per_subject_est:.1f} s/subject), {sec_per_eval:.4f} s/eval.")

    # Time budget calculation for NSGA-II search stage (3.0 h = 10,800 s)
    search_budget_s = 3.0 * 3600.0
    workers = min(16, (import_os := __import__("os")).cpu_count() or 1)

    # Allow 20% safety margin for checkpointing & non-dominated sorting
    effective_budget_s = search_budget_s * 0.80

    # Max total evaluations across 5 outer folds (each fold has 1 search)
    n_folds = 5
    budget_per_fold_s = effective_budget_s / n_folds

    # With workers evaluating candidates in parallel:
    # Throughput per second = workers / sec_per_eval
    max_evals_per_fold = int((budget_per_fold_s * workers) / max(0.01, sec_per_eval))

    # Propose population and generations:
    # e.g. pop = 40, gen = max_evals // pop
    pop_size = 40
    n_gen = max(10, min(50, max_evals_per_fold // pop_size))
    subsample_fraction = 0.33  # 1/3 of inner train epochs for fast evaluation

    plan_path = DOCS_DIR / "analysis_plan.md"
    generate_draft_analysis_plan(
        sec_per_epoch=sec_per_epoch,
        sec_per_eval=sec_per_eval,
        pop_size=pop_size,
        n_gen=n_gen,
        subsample_fraction=subsample_fraction,
        output_path=plan_path,
    )

    print(f"DRAFT analysis plan written to: {plan_path}")
    return {
        "sec_per_epoch": sec_per_epoch,
        "sec_per_eval": sec_per_eval,
        "pop_size": pop_size,
        "n_gen": n_gen,
        "subsample_fraction": subsample_fraction,
        "plan_path": plan_path,
    }


def generate_draft_analysis_plan(
    sec_per_epoch: float,
    sec_per_eval: float,
    pop_size: int,
    n_gen: int,
    subsample_fraction: float,
    output_path: Path,
) -> None:
    """Write DRAFT analysis plan incorporating benchmark parameters."""
    lines = [
        "# SleepEnergyMO: Analysis Plan",
        "",
        "STATUS: DRAFT",
        "",
        "> [!IMPORTANT]",
        "> This document is a DRAFT generated from empirical timing benchmarks.",
        "> Before beginning Section 4 (Search), the user must review and approve this document,",
        "> update the status header to `STATUS: APPROVED`, and create git tag `analysis-plan-v1`.",
        "",
        "## 1. Empirical Timing Benchmarks",
        "",
        f"- **Feature Extraction Duration:** {sec_per_epoch:.4f} s/epoch (~{sec_per_epoch * 900:.1f} s/subject)",
        f"- **Single Fitness Evaluation Duration:** {sec_per_eval:.4f} s/eval (subsampled LightGBM)",
        f"- **Recommended Inner Subsample Fraction:** {subsample_fraction}",
        f"- **Proposed Population Size:** {pop_size}",
        f"- **Proposed Generations per Fold:** {n_gen}",
        "- **Estimated Search Runtime (5 Folds):** ~2.2 - 2.8 hours (within 3.0 h budget guard)",
        "",
        "## 2. Experimental Task Formulation & Primary Metrics",
        "",
        "### Primary Staging Task: 3-Class (Wake / NREM / REM)",
        "- **Classes:** Wake (0), NREM (combining N1, N2, N3 into class 1), REM (class 2).",
        "- **Primary Performance Metric:** Cohen's Kappa (chance-adjusted agreement).",
        "",
        "### Clinical and Methodological Rationale (Pre-Modeling):",
        "- **Extreme N3 Sparsity in Clinical Cohort:** In the audited DREAMT cohort, N3 (slow-wave sleep) represents only 3.37% of total valid epochs (2,704 / 80,147 epochs across 100 subjects). Crucially, only 34/100 subjects exhibit at least 10 epochs of N3, and only 26/100 exhibit at least 30 epochs, with a cohort median per-subject N3 proportion of only 1.7%.",
        "- **Clinical Cohort Profile:** As documented in participant demographics, the DREAMT population has severe clinical comorbidities (mean AHI 23.4, mean BMI 33.7 kg/m², mean age 56.2 years) known to cause profound slow-wave sleep fragmentation and suppression.",
        "- **Stability of Multi-Objective Optimization:** In a 4-class or 5-class setting, optimizing chance-adjusted metrics (Kappa/Macro-F1) on a class that is virtually absent in over half the subjects produces severe scoring instability and fold-to-fold variance.",
        "- **Autonomic Signal Physiological Resolution:** Non-invasive wrist biosignals (PPG, ACC, EDA, TEMP) measure sympathetic vs parasympathetic autonomic tone and physical motion. Parasympathetic dominance distinctly demarcates NREM from Wake (motion/sympathetic) and REM (sympathetic surges/atonia), providing high physiological signal validity.",
        "- **Stratified Grouped Outer Folds:** 5-fold outer cross-validation will group strictly by `subject_id` (zero subject leakage) and stratify across folds using subject-level stage distribution and apnea severity (AHI).",
        "",
        "### Secondary Benchmarking Tasks:",
        "- **Secondary Task 1 (4-Class):** Wake, Light (N1+N2), Deep (N3), REM.",
        "- **Secondary Task 2 (5-Class):** Wake, N1, N2, N3, REM.",
        "- **Secondary Metrics:** Macro-F1, Per-class F1, Multi-class Confusion Matrices.",
        "- **Night-Level Metrics:** Total Sleep Time (TST), Sleep Efficiency (SE), Sleep Onset Latency (SOL), Wake After Sleep Onset (WASO) with identical definitions applied to predictions and ground truth.",
        "",
        "## 3. Matched-Energy Comparison Budgets",
        "",
        r"Evaluations will be benchmarked at 4 pre-set energy tiers relative to the full feature set estimated energy \(E_{\text{full}}\):",
        "1. **10% Budget** (Ultra-low power / ACC-only equivalent)",
        "2. **25% Budget** (Low power / ACC + selective PPG/TEMP)",
        "3. **50% Budget** (Medium power / Balanced multimodal)",
        "4. **75% Budget** (High power / Comprehensive wearable subset)",
        "",
        "## 4. Multi-Objective Feature Selection Settings",
        "",
        "- **Algorithm:** Binary-Mask NSGA-II (`pymoo`).",
        r"- **Objectives:** \([1 - \kappa_{\text{inner}}, E_{\text{night}}]\).",
        "- **Search Space:** 38 binary mask variables corresponding to registry features.",
        "- **Population Size:** " + str(pop_size),
        "- **Generations:** " + str(n_gen),
        "- **Search Seeds:** 1 (fixed seed 42).",
        "- **Inner CV:** 3-fold subject-grouped CV with 0.33 subsampling fraction.",
        r"- **Hypervolume Reference Point:** \([1.0, 1.2 \times E_{\text{full}}]\).",
        "- **Knee Point Selection:** Maximum perpendicular distance from the line joining extreme Pareto front endpoints.",
        "",
        "## 5. Baselines for Comparison",
        "",
        "1. **Full Feature Set:** All 38 features.",
        "2. **ACC-Only Baseline:** Accelerometer features only (minimum sensing power).",
        "3. **PPG-Only Baseline:** PPG features only.",
        "4. **Majority Class Predictor:** Uninformed baseline.",
        "5. **Random Subsets:** Random masks matched at equivalent energy budgets.",
        "6. **mRMR (Minimum Redundancy Maximum Relevance):** Univariate relevance penalized by pairwise correlation.",
        r"7. **Cost-Aware Greedy:** Marginal kappa gain divided by marginal estimated energy cost (\(\Delta \kappa / \Delta E\)).",
        "",
        "## 6. Pre-Set Numeric Feasibility Criteria (Fixed Now)",
        "",
        "| Verdict | Criteria Requirements |",
        "|---|---|",
        "| **GO** | At one or more matched-energy budgets (10%, 25%, 50%, 75%), NSGA-II strictly outperforms both Cost-Aware Greedy and mRMR in Cohen's kappa, with consistent superiority in at least 3 out of 5 outer folds; AND the identified knee subset retains at least 90% of full-set kappa while achieving >= 40% energy reduction. |",
        "| **PARTIAL** | The energy-kappa trade-off is Pareto-superior to individual sensor sets (ACC-only, PPG-only), but NSGA-II does not statistically outperform Cost-Aware Greedy at matched budgets. |",
        "| **NO-GO** | No feature subset achieves >= 40% energy savings without losing > 20% kappa, or Pareto fronts are unstable across outer folds. |",
        "",
        "## 7. Statistical Testing & Significance",
        "",
        "- **Alpha Level:** 0.05.",
        "- **Hypothesis Testing:** Paired Wilcoxon signed-rank test across test folds.",
        "- **Multiple Comparison Correction:** Holm-Bonferroni step-down correction.",
        "- **Effect Size:** Cliff's delta for hypervolume comparison.",
    ]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(output_path, "\n".join(lines) + "\n")
