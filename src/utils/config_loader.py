import os
from pathlib import Path

import yaml


def load_config(config_path: str | None = None) -> dict:
    if config_path is None:
        config_path = str(
            Path(__file__).resolve().parent.parent.parent / "config" / "default_config.yaml"
        )
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)
