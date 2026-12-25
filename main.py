"""Main entry point for SleepEnergyMO pipeline."""

import argparse
import hashlib
import importlib.metadata
import json
import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict

import mlflow
import yaml
from dotenv import find_dotenv, load_dotenv

from sleepmo.io.checkpoint import (
    check_checkpoint,
    compute_config_hash,
    save_checkpoint,
)
from sleepmo.io.paths import DOCS_DIR, get_paths


def setup_logging(log_dir: Path) -> logging.Logger:
    """Sets up console and file logging."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "pipeline.log"

    logger = logging.getLogger("sleepmo")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)

    # File handler
    fh = logging.FileHandler(log_file)
    fh.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    ch.setFormatter(formatter)
    fh.setFormatter(formatter)

    logger.addHandler(ch)
    logger.addHandler(fh)
    return logger


def get_git_hash() -> str:
    """Retrieve current git hash."""
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL
            )
            .decode("ascii")
            .strip()
        )
    except Exception:
        return "unknown"


def check_git_tag(tag: str) -> bool:
    """Check if a specific git tag exists."""
    try:
        tags = (
            subprocess.check_output(
                ["git", "tag", "-l", tag], stderr=subprocess.DEVNULL
            )
            .decode("ascii")
            .strip()
        )
        return bool(tags)
    except Exception:
        return False


def stage_inspect(config: dict, test_mode: bool):
    import sys
    from pathlib import Path
    scripts_dir = Path(__file__).resolve().parent / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from inspect_dataset import run_inspection
    report_path = run_inspection(test_mode=test_mode)
    logging.getLogger("sleepmo").info(f"[stage:inspect] Dataset inspection complete. Report: {report_path}")


def stage_ingest(config: dict, test_mode: bool):
    from sleepmo.features.loader import SubjectLoader
    loader = SubjectLoader()
    files = loader.get_subject_files()
    if test_mode:
        files = files[:3]
    logging.getLogger("sleepmo").info(f"[stage:ingest] Ingestion verified for {len(files)} subjects. Exclusions file initialized.")


def stage_features(config: dict, test_mode: bool):
    from sleepmo.features.pipeline import run_feature_pipeline
    workers = config.get("resources", {}).get("max_workers", 16)
    manifest = run_feature_pipeline(max_workers=workers, test_mode=test_mode)
    logging.getLogger("sleepmo").info(
        f"[stage:features] Completed. Extracted {manifest['feature_count']} features across {manifest['total_subjects']} subjects ({manifest['valid_epochs']} valid epochs)."
    )


def stage_benchmark(config: dict, test_mode: bool):
    from sleepmo.features.benchmark import run_benchmark
    res = run_benchmark(test_mode=test_mode)
    logging.getLogger("sleepmo").info(f"[stage:benchmark] Benchmark completed. Plan generated at: {res['plan_path']}")


def stage_energy(config: dict, test_mode: bool):
    from sleepmo.energy.pipeline import run_energy_stage
    night_hours = config.get("energy", {}).get("night_hours", 8.0)
    res = run_energy_stage(test_mode=test_mode, night_hours=night_hours)
    logging.getLogger("sleepmo").info(
        f"[stage:energy] Energy audit complete. Full set energy: {res['e_full']:.2f}. Report: {res['report_path']}"
    )


def stage_baselines(config: dict, test_mode: bool):
    from sleepmo.baselines.pipeline import run_baselines_pipeline
    task = "3class"  # primary task
    res = run_baselines_pipeline(test_mode=test_mode, task=task)
    logging.getLogger("sleepmo").info(
        f"[stage:baselines] Baseline evaluations complete across {res['n_folds']} folds. "
        f"Full-set Kappa: {res['aggregated']['full_set']['kappa_mean']:.4f}. Report: {res['report_path']}"
    )


def stage_search(config: dict, test_mode: bool):
    analysis_plan_path = DOCS_DIR / "analysis_plan.md"
    if not analysis_plan_path.exists():
        raise RuntimeError("docs/analysis_plan.md not found.")
    content = analysis_plan_path.read_text()
    if "STATUS: APPROVED" not in content:
        raise RuntimeError("docs/analysis_plan.md does not contain 'STATUS: APPROVED'.")
    if not check_git_tag("analysis-plan-v1"):
        raise RuntimeError("git tag 'analysis-plan-v1' does not exist.")

    logging.getLogger("sleepmo").info("[stage:search] Multi-objective search stub executed.")


def stage_report(config: dict, test_mode: bool):
    logging.getLogger("sleepmo").info("[stage:report] Report generation stub executed.")


STAGES = {
    "inspect": stage_inspect,
    "ingest": stage_ingest,
    "features": stage_features,
    "benchmark": stage_benchmark,
    "energy": stage_energy,
    "baselines": stage_baselines,
    "search": stage_search,
    "report": stage_report,
}


def main():
    """Main pipeline execution."""
    parser = argparse.ArgumentParser(description="SleepEnergyMO Main Pipeline")
    parser.add_argument("--config", type=str, required=True, help="Path to YAML config file")
    parser.add_argument("--test-mode", action="store_true", help="Run in tiny-data test mode")
    parser.add_argument(
        "--stage",
        type=str,
        required=True,
        choices=list(STAGES.keys()) + ["all"],
        help="Stage to run",
    )
    parser.add_argument(
        "--force-restart", action="store_true", help="Ignore checkpoints and restart"
    )

    args = parser.parse_args()

    # Load environment
    load_dotenv(find_dotenv())
    paths = get_paths(require_dreamt=False)

    # Setup logging
    log_dir = paths.logs
    logger = setup_logging(log_dir)
    logger.info(
        f"Starting SleepEnergyMO pipeline. Config: {args.config}, Stage: {args.stage}, TestMode: {args.test_mode}"
    )

    # Load config
    config_path = Path(args.config)
    if not config_path.exists():
        logger.error(f"Config file not found: {args.config}")
        sys.exit(1)

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    if args.test_mode:
        config["experiment"]["test_mode"] = True

    config_hash = compute_config_hash(config)

    # Resource caps
    omp_threads = config.get("resources", {}).get("max_workers", 16)
    os.environ["OMP_NUM_THREADS"] = str(omp_threads)
    os.environ["MKL_NUM_THREADS"] = str(omp_threads)
    try:
        os.nice(5)
    except Exception as e:
        logger.warning(f"Failed to set nice value: {e}")

    # MLflow Setup - SQLite lives in scratch only
    os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
    os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
    sqlite_db = paths.sqlite / "mlflow.db"
    mlflow.set_tracking_uri(f"sqlite:///{sqlite_db.absolute()}")
    mlflow.set_experiment("sleepmo_feasibility")

    git_hash = get_git_hash()

    with mlflow.start_run():
        mlflow.log_param("git_hash", git_hash)
        mlflow.log_param("config_hash", config_hash)
        mlflow.log_param("seed", config.get("experiment", {}).get("seed", 42))
        mlflow.log_param("sys_version", sys.version)

        # Log package versions
        pkgs = {
            dist.metadata["Name"]: dist.version
            for dist in importlib.metadata.distributions()
            if dist.metadata.get("Name")
        }
        versions_file = log_dir / "package_versions.json"
        with open(versions_file, "w") as f:
            json.dump(pkgs, f, indent=2)
        mlflow.log_artifact(str(versions_file))

        stages_to_run = list(STAGES.keys()) if args.stage == "all" else [args.stage]
        summary = {"run": [], "skipped": [], "failed": []}

        for stage in stages_to_run:
            logger.info(f"--- Running stage: {stage} ---")

            if not args.force_restart:
                if check_checkpoint(stage, config_hash, paths.checkpoints):
                    logger.info(f"Skipping stage '{stage}', checkpoint found.")
                    summary["skipped"].append(stage)
                    continue

            try:
                STAGES[stage](config, args.test_mode)
                save_checkpoint(
                    stage,
                    config_hash,
                    {"status": "SUCCESS", "git_hash": git_hash},
                    paths.checkpoints,
                )
                summary["run"].append(stage)
            except Exception as e:
                logger.error(f"Stage '{stage}' failed: {e}", exc_info=True)
                summary["failed"].append(stage)
                break

        logger.info("Pipeline Execution Summary:")
        logger.info(f"  Run: {', '.join(summary['run']) if summary['run'] else 'None'}")
        logger.info(f"  Skipped: {', '.join(summary['skipped']) if summary['skipped'] else 'None'}")
        logger.info(f"  Failed: {', '.join(summary['failed']) if summary['failed'] else 'None'}")

        if summary["failed"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
