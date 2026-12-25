"""
Comprehensive baseline evaluation pipeline.
Evaluates:
- Majority Class
- Full Feature Set (all 40 features)
- ACC-Only Baseline (12 features)
- PPG-Only Baseline (20 features)
- Matched-Energy Tiers (10%, 25%, 50%, 75%):
  - Random Subsets
  - mRMR
  - Cost-Aware Greedy
Evaluated across 5 outer subject-grouped folds (or 1 fold in test-mode).
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from sleepmo.cv.guards import assert_no_subject_overlap
from sleepmo.cv.split import get_outer_folds, map_labels_to_task
from sleepmo.energy.model import EnergyModel
from sleepmo.features.registry import get_feature_registry
from sleepmo.io.atomic import atomic_write, atomic_write_json
from sleepmo.io.paths import get_paths
from sleepmo.models.classifier import get_sleep_classifier
from sleepmo.models.metrics import compute_classification_metrics, evaluate_cohort_night_metrics
from sleepmo.utils.progress import StageProgress
from .selectors import (
    select_cost_aware_greedy_features,
    select_mrmr_features,
    select_random_matched_energy_mask,
)


def run_baselines_pipeline(
    test_mode: bool = False,
    task: str = "3class",
    n_folds: int = 5,
    max_subjects: Optional[int] = None,
    seed: int = 42,
) -> Dict[str, Any]:
    """Execute complete 5-fold baseline evaluation suite."""
    paths = get_paths(require_dreamt=False)
    valid_parquet = paths.output_dir / "features" / "cohort_features_valid.parquet"

    if not valid_parquet.exists():
        raise FileNotFoundError(f"Extracted valid features file not found: {valid_parquet}")

    print(f"Loading valid cohort features from: {valid_parquet}")
    df = pd.read_parquet(valid_parquet)

    if max_subjects is not None:
        subjs = df["subject_id"].unique()[:max_subjects]
        df = df[df["subject_id"].isin(subjs)].copy()

    if test_mode:
        # Fast test-mode execution: take up to 3 subjects, 1 fold
        subjs = df["subject_id"].unique()[:3]
        df = df[df["subject_id"].isin(subjs)].copy()
        n_folds = 2  # Min 2 splits for KFold

    energy_model = EnergyModel()
    reg = get_feature_registry()
    feature_names = energy_model.feature_names
    n_features = len(feature_names)

    # Automated check: input columns must strictly equal registry's 40 features
    expected_registry_features = set(reg.get_feature_names())
    assert set(feature_names) == expected_registry_features, (
        f"Feature mismatch: energy model has {len(feature_names)} features, registry has {len(expected_registry_features)}"
    )
    for forbidden in ["epoch_idx", "timestamp_start", "label", "raw_label", "target", "subject_id"]:
        assert forbidden not in feature_names, (
            f"CRITICAL LEAKAGE: Metadata or label column '{forbidden}' found in feature inputs!"
        )

    # Full set energy and matched budgets
    full_mask = np.ones(n_features, dtype=bool)
    e_full = energy_model.energy_of(full_mask)
    budgets = {
        "10%": 0.10 * e_full,
        "25%": 0.25 * e_full,
        "50%": 0.50 * e_full,
        "75%": 0.75 * e_full,
    }

    # Sensor masks
    acc_mask = np.array([reg.get_feature_meta(f)["sensor"] == "ACC" for f in feature_names])
    ppg_mask = np.array([reg.get_feature_meta(f)["sensor"] == "PPG" for f in feature_names])

    # Map target labels
    y_all = map_labels_to_task(df["label"].values, task=task)
    df["target"] = y_all

    folds = get_outer_folds(df, n_folds=n_folds, seed=seed, task=task)
    if test_mode:
        folds = folds[:1]  # evaluate 1 fold in test mode

    total_units = len(folds)
    progress = StageProgress(
        stage_name="baselines_evaluation",
        total_units=total_units,
        time_budget_seconds=1800.0 if not test_mode else 30.0,
        benchmark_seconds_per_unit=60.0 if not test_mode else 1.0,
        log_dir=paths.logs,
    )

    print(f"Starting baseline evaluations: {len(folds)} outer folds, primary task: {task}.")

    fold_results = []

    for fold_i, (train_idx, test_idx) in enumerate(folds):
        train_df = df.iloc[train_idx].copy()
        test_df = df.iloc[test_idx].copy()

        # Assert zero leakage
        assert_no_subject_overlap(train_df["subject_id"].unique(), test_df["subject_id"].unique())

        X_train_full = train_df[feature_names].values
        y_train = train_df["target"].values
        X_test_full = test_df[feature_names].values
        y_test = test_df["target"].values

        fold_record: Dict[str, Any] = {"fold": fold_i, "methods": {}}

        def _evaluate_mask(name: str, mask: np.ndarray) -> Dict[str, Any]:
            cols = np.where(mask)[0]
            e_val = energy_model.energy_of(mask)

            if len(cols) == 0:
                # Predict majority class
                mode_cls = int(pd.Series(y_train).mode()[0])
                preds = np.full_like(y_test, mode_cls)
            else:
                clf = get_sleep_classifier(
                    task=task,
                    n_estimators=35 if test_mode else 70,
                    random_state=seed + fold_i,
                    n_jobs=4,
                )
                clf.fit(X_train_full[:, cols], y_train)
                preds = clf.predict(X_test_full[:, cols])

            cls_metrics = compute_classification_metrics(y_test, preds, task=task)

            # Evaluate night-level metrics
            test_eval_df = test_df.copy()
            test_eval_df["y_true"] = y_test
            test_eval_df["y_pred"] = preds
            night_metrics = evaluate_cohort_night_metrics(test_eval_df)

            return {
                "kappa": cls_metrics["kappa"],
                "macro_f1": cls_metrics["macro_f1"],
                "per_class_f1": cls_metrics["per_class_f1"],
                "energy": e_val,
                "n_features": int(np.sum(mask)),
                "active_features": [feature_names[c] for c in cols],
                "TST_mae_min": night_metrics["TST_mae_min"],
                "SE_mae_pct": night_metrics["SE_mae_pct"],
                "SOL_mae_min": night_metrics["SOL_mae_min"],
                "WASO_mae_min": night_metrics["WASO_mae_min"],
            }

        # 1. Majority Class Predictor
        fold_record["methods"]["majority_class"] = _evaluate_mask("majority_class", np.zeros(n_features, dtype=bool))

        # 2. Full Feature Set
        fold_record["methods"]["full_set"] = _evaluate_mask("full_set", full_mask)

        # 3. ACC-Only Baseline
        fold_record["methods"]["acc_only"] = _evaluate_mask("acc_only", acc_mask)

        # 4. PPG-Only Baseline
        fold_record["methods"]["ppg_only"] = _evaluate_mask("ppg_only", ppg_mask)

        # 5. Matched-Energy Tiers: Random, mRMR, Cost-Aware Greedy
        for tier_name, b_val in budgets.items():
            # Random matched subset (within +-10% tolerance)
            rand_mask = select_random_matched_energy_mask(
                energy_model, b_val, tolerance=0.10, seed=seed + fold_i * 100 + list(budgets.keys()).index(tier_name) * 13
            )
            fold_record["methods"][f"random_{tier_name}"] = _evaluate_mask(f"random_{tier_name}", rand_mask)

            # mRMR (fitted on X_train only)
            mrmr_mask = select_mrmr_features(X_train_full, y_train, energy_model, b_val)
            fold_record["methods"][f"mrmr_{tier_name}"] = _evaluate_mask(f"mrmr_{tier_name}", mrmr_mask)

            # Cost-Aware Greedy (fitted on X_train only)
            greedy_mask = select_cost_aware_greedy_features(
                X_train_full, y_train, energy_model, b_val, task=task, seed=seed + fold_i
            )
            fold_record["methods"][f"greedy_{tier_name}"] = _evaluate_mask(f"greedy_{tier_name}", greedy_mask)

        fold_results.append(fold_record)
        progress.update(fold_i + 1)

    progress.finish()

    # Aggregate across folds
    method_names = list(fold_results[0]["methods"].keys())
    aggregated: Dict[str, Any] = {}

    for m in method_names:
        kappas = [f["methods"][m]["kappa"] for f in fold_results]
        macro_f1s = [f["methods"][m]["macro_f1"] for f in fold_results]
        energies = [f["methods"][m]["energy"] for f in fold_results]
        n_feats = [f["methods"][m]["n_features"] for f in fold_results]
        tst_maes = [f["methods"][m]["TST_mae_min"] for f in fold_results]
        se_maes = [f["methods"][m]["SE_mae_pct"] for f in fold_results]
        waso_maes = [f["methods"][m]["WASO_mae_min"] for f in fold_results]

        aggregated[m] = {
            "kappa_mean": float(np.mean(kappas)),
            "kappa_std": float(np.std(kappas)),
            "macro_f1_mean": float(np.mean(macro_f1s)),
            "macro_f1_std": float(np.std(macro_f1s)),
            "energy_mean": float(np.mean(energies)),
            "energy_std": float(np.std(energies)),
            "n_features_mean": float(np.mean(n_feats)),
            "n_features_std": float(np.std(n_feats)),
            "TST_mae_mean": float(np.mean(tst_maes)),
            "TST_mae_std": float(np.std(tst_maes)),
            "SE_mae_mean": float(np.mean(se_maes)),
            "SE_mae_std": float(np.std(se_maes)),
            "WASO_mae_mean": float(np.mean(waso_maes)),
            "WASO_mae_std": float(np.std(waso_maes)),
            "per_fold_kappas": kappas,
        }

    # Save per_fold_baselines.csv
    baselines_out_dir = paths.output_dir / "baselines"
    baselines_out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for f_i, fold in enumerate(fold_results):
        for m in sorted(method_names):
            m_data = fold["methods"][m]
            if "10%" in m:
                b_tier = "10%"
                t_energy = budgets["10%"]
            elif "25%" in m:
                b_tier = "25%"
                t_energy = budgets["25%"]
            elif "50%" in m:
                b_tier = "50%"
                t_energy = budgets["50%"]
            elif "75%" in m:
                b_tier = "75%"
                t_energy = budgets["75%"]
            elif m == "majority_class":
                b_tier = "unconstrained"
                t_energy = 0.0
            elif m == "full_set":
                b_tier = "100%"
                t_energy = e_full
            elif m == "acc_only":
                b_tier = "acc_only"
                t_energy = energy_model.energy_of([reg.get_feature_meta(f)["sensor"] == "ACC" for f in feature_names])
            elif m == "ppg_only":
                b_tier = "ppg_only"
                t_energy = energy_model.energy_of([reg.get_feature_meta(f)["sensor"] == "PPG" for f in feature_names])
            else:
                b_tier = "other"
                t_energy = m_data["energy"]

            rows.append({
                "fold": f_i,
                "method": m,
                "budget_tier": b_tier,
                "target_energy": round(t_energy, 2),
                "achieved_energy": round(m_data["energy"], 2),
                "n_features": m_data["n_features"],
                "kappa": round(m_data["kappa"], 4),
                "macro_f1": round(m_data["macro_f1"], 4),
                "TST_mae_min": round(m_data["TST_mae_min"], 2),
                "SE_mae_pct": round(m_data["SE_mae_pct"], 2),
                "WASO_mae_min": round(m_data["WASO_mae_min"], 2),
            })

    per_fold_df = pd.DataFrame(rows)
    per_fold_csv = baselines_out_dir / "per_fold_baselines.csv"
    per_fold_df.to_csv(per_fold_csv, index=False)

    # Generate Markdown Report
    report_path = baselines_out_dir / "baseline_report.md"

    report_lines = [
        "# Baseline Performance Evaluation Report",
        "",
        f"**Primary Task:** {task} (0=Wake, 1=NREM [N1+N2+N3], 2=REM)",
        f"**Outer Folds Evaluated:** {len(fold_results)} (Subject-Grouped Stratified CV, zero leakage)",
        f"**Energy Stamp:** `{energy_model.stamp}`",
        "",
        "---",
        "",
        "## 1. Summary Performance Across Methods",
        "",
        "| Method / Budget Tier | Mean Energy | Active Feats | Cohen's Kappa (Mean ± SD) | Macro-F1 (Mean ± SD) | TST MAE (min ± SD) | SE MAE (% ± SD) | WASO MAE (min ± SD) |",
        "|---|---|---|---|---|---|---|---|",
    ]

    for m in method_names:
        stats = aggregated[m]
        report_lines.append(
            f"| `{m}` | {stats['energy_mean']:.2f} | {stats['n_features_mean']:.1f} | "
            f"**{stats['kappa_mean']:.4f}** ± {stats['kappa_std']:.4f} | "
            f"{stats['macro_f1_mean']:.4f} ± {stats['macro_f1_std']:.4f} | "
            f"{stats['TST_mae_mean']:.1f} ± {stats['TST_mae_std']:.1f} | "
            f"{stats['SE_mae_mean']:.2f}% ± {stats['SE_mae_std']:.2f}% | "
            f"{stats['WASO_mae_mean']:.1f} ± {stats['WASO_mae_std']:.1f} |"
        )

    report_lines.extend([
        "",
        "---",
        "",
        "## 2. Key Findings & Sanity Checks",
        "",
        f"- **Majority Class Kappa:** {aggregated['majority_class']['kappa_mean']:.4f} (verifies zero chance agreement baseline).",
        f"- **Full Feature Set Kappa:** {aggregated['full_set']['kappa_mean']:.4f} ± {aggregated['full_set']['kappa_std']:.4f} at {aggregated['full_set']['energy_mean']:.1f} energy.",
        f"- **ACC-Only Kappa:** {aggregated['acc_only']['kappa_mean']:.4f} at {aggregated['acc_only']['energy_mean']:.1f} energy.",
        f"- **PPG-Only Kappa:** {aggregated['ppg_only']['kappa_mean']:.4f} at {aggregated['ppg_only']['energy_mean']:.1f} energy.",
        "- **Data Leakage & Input Verification:** Zero subject overlap strictly verified across all outer folds. Automated column checks confirmed input features match the registry's 40 features with zero metadata/label contamination.",
        "",
    ])

    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    out_payload = {
        "task": task,
        "n_folds": len(fold_results),
        "aggregated": aggregated,
        "fold_results": fold_results,
        "report_path": str(report_path),
    }

    json_path = baselines_out_dir / "baseline_results.json"
    atomic_write_json(json_path, out_payload, scratch_dir=paths.scratch_dir)

    print(f"Baselines pipeline complete. Summary written to: {report_path}")
    return out_payload
