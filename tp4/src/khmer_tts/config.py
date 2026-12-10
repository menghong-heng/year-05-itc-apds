"""Configuration loading and path resolution for the training stages."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

STAGE_FILES = {1: "stage1.yaml", 2: "stage2.yaml", 3: "stage3.yaml"}


def find_repo_root(start: str | Path | None = None) -> Path:
    """Return the repository root by walking up from ``start``.

    The root is identified by the presence of ``configs/`` and
    ``src/khmer_tts/`` so that notebooks can be launched from either the
    repository root or the ``notebooks/`` directory.
    """
    current = Path(start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "configs").is_dir() and (candidate / "src" / "khmer_tts").is_dir():
            return candidate
    raise FileNotFoundError(
        "Could not locate the repository root. Set KHMER_SPARKTTS_ROOT to the "
        "directory that contains configs/ and src/."
    )


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file as a dictionary."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a mapping in {path}, got {type(data).__name__}")
    return data


def resolve_path(value: str | Path, root: Path) -> Path:
    """Resolve a possibly relative path against the repository root."""
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def load_stage_config(
    stage: int,
    root: str | Path | None = None,
    configs_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Load one stage configuration and add resolved path helpers.

    The returned dictionary contains the raw YAML plus these private keys:

    ``_root``           repository root
    ``_config_path``    path of the YAML file
    ``_output_dir``     resolved training output directory
    ``_tokenized_dir``  resolved cached tokenized dataset directory
    ``_init_from``      resolved starting checkpoint, or ``None`` for stage 1
    """
    stage = int(stage)
    if stage not in STAGE_FILES:
        raise ValueError(f"Stage must be one of {sorted(STAGE_FILES)}, got {stage}")

    root = find_repo_root(root)
    configs_dir = Path(configs_dir) if configs_dir else root / "configs"
    config_path = configs_dir / STAGE_FILES[stage]
    config = load_yaml(config_path)

    if int(config.get("stage", -1)) != stage:
        raise ValueError(
            f"{config_path} declares stage {config.get('stage')!r}, expected {stage}"
        )

    config["_root"] = root
    config["_config_path"] = config_path
    config["_output_dir"] = resolve_path(config["output_dir"], root)
    config["_tokenized_dir"] = resolve_path(config["data"]["tokenized_dir"], root)
    init_from = config.get("init_from")
    config["_init_from"] = resolve_path(init_from, root) if init_from else None
    return config


def check_stage_inputs(config: dict[str, Any]) -> None:
    """Raise a clear error when a stage's starting checkpoint is missing."""
    stage = int(config["stage"])
    init_from = config["_init_from"]
    if stage == 1:
        return
    if init_from is None:
        raise ValueError(f"Stage {stage} does not define init_from")
    if not (init_from / "model.safetensors").exists():
        raise FileNotFoundError(
            f"Stage {stage} expects the previous stage at {init_from}, but "
            "model.safetensors is missing. Intermediate checkpoints are not "
            "distributed with this repository; train the preceding stage first "
            "or set init_from in the stage configuration."
        )
