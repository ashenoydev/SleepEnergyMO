"""Path management and validation module."""
import os
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Union
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[3]
DOCS_DIR = REPO_ROOT / "docs"
CONFIGS_DIR = REPO_ROOT / "configs"
SCRIPTS_DIR = REPO_ROOT / "scripts"


@dataclass
class ProjectPaths:
    data_dir: Path
    output_dir: Path
    scratch_dir: Path
    
    # Subdirectories
    features: Path
    metrics: Path
    figures: Path
    tables: Path
    panel: Path
    
    checkpoints: Path
    logs: Path
    cache: Path
    sqlite: Path


def find_env_file() -> Optional[Path]:
    """Find .env file starting from this file's path upwards, looking for pyproject.toml."""
    env_file = os.environ.get('SLEEPMO_ENV_FILE')
    if env_file:
        p = Path(env_file).resolve()
        if p.exists():
            return p
            
    current = Path(__file__).resolve().parent
    for _ in range(10):
        if (current / "pyproject.toml").exists():
            env_path = current / ".env"
            if env_path.exists():
                return env_path
            break
        if current.parent == current:
            break
        current = current.parent
    return None


def validate_paths(
    data_dir: Union[str, Path],
    output_dir: Union[str, Path],
    scratch_dir: Union[str, Path],
    require_dreamt: bool = True,
) -> ProjectPaths:
    """Validate directory requirements and initialize subdirectories."""
    data_p = Path(data_dir).resolve()
    output_p = Path(output_dir).resolve()
    scratch_p = Path(scratch_dir).resolve()

    # Rule 1: Three distinct directories
    if len({data_p, output_p, scratch_p}) != 3:
        raise ValueError("DATA_DIR, OUTPUT_DIR, and SCRATCH_DIR must be three distinct directories.")

    # Rule 2: SCRATCH_DIR must not be under Syncthing
    if any(p.name.lower() == 'syncthing' for p in scratch_p.parents) or scratch_p.name.lower() == 'syncthing':
        raise ValueError(f"SCRATCH_DIR ({scratch_p}) must NOT be under a Syncthing root.")

    # Rule 3: DATA_DIR must not be inside Code or Light_Outputs
    if any(part in ('Code', 'Light_Outputs') for part in data_p.parts):
        raise ValueError("DATA_DIR must not be inside the Code or Light_Outputs directory trees.")

    # Rule 4: DATA_DIR must exist
    if not data_p.exists():
        raise FileNotFoundError(f"DATA_DIR ({data_p}) does not exist.")

    # Rule 5: dreamt folder existence
    if require_dreamt and not (data_p / 'dreamt').exists():
        raise FileNotFoundError(f"DATA_DIR ({data_p}) must contain a 'dreamt' subdirectory.")

    output_p.mkdir(parents=True, exist_ok=True)
    scratch_p.mkdir(parents=True, exist_ok=True)

    paths = ProjectPaths(
        data_dir=data_p,
        output_dir=output_p,
        scratch_dir=scratch_p,
        features=output_p / 'features',
        metrics=output_p / 'metrics',
        figures=output_p / 'figures',
        tables=output_p / 'tables',
        panel=output_p / 'panel',
        checkpoints=scratch_p / 'checkpoints',
        logs=scratch_p / 'logs',
        cache=scratch_p / 'cache',
        sqlite=scratch_p / 'sqlite',
    )

    for d in [
        paths.features, paths.metrics, paths.figures, paths.tables, paths.panel,
        paths.checkpoints, paths.logs, paths.cache, paths.sqlite
    ]:
        d.mkdir(parents=True, exist_ok=True)

    return paths


def get_paths(require_dreamt: bool = True) -> ProjectPaths:
    """Resolve and validate paths from environment or .env file."""
    env_path = find_env_file()
    if env_path:
        load_dotenv(env_path)

    data_str = os.environ.get('DATA_DIR')
    output_str = os.environ.get('OUTPUT_DIR')
    scratch_str = os.environ.get('SCRATCH_DIR')

    if not all([data_str, output_str, scratch_str]):
        raise ValueError("DATA_DIR, OUTPUT_DIR, and SCRATCH_DIR must be set in environment or .env file.")

    return validate_paths(data_str, output_str, scratch_str, require_dreamt=require_dreamt)


def get_dreamt_path() -> Path:
    """Return path to the dreamt dataset folder."""
    return get_paths().data_dir / 'dreamt'


def __getattr__(name: str):
    """Dynamic resolution of directory paths for module-level imports."""
    if name in ('DATA_DIR', 'OUTPUT_DIR', 'SCRATCH_DIR'):
        paths = get_paths(require_dreamt=False)
        return getattr(paths, name.lower())
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
