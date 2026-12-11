"""Loads the YAML content files once. Edit the YAML to change questions, words or advice: no code change needed."""
from functools import lru_cache

import yaml

from .settings import CONFIG_DIR


@lru_cache
def facts() -> dict:
    return yaml.safe_load((CONFIG_DIR / "facts.yaml").read_text(encoding="utf-8"))


@lru_cache
def lines() -> dict:
    return yaml.safe_load((CONFIG_DIR / "lines.yaml").read_text(encoding="utf-8"))


@lru_cache
def rules() -> dict:
    return yaml.safe_load((CONFIG_DIR / "rules.yaml").read_text(encoding="utf-8"))


@lru_cache
def demo() -> dict:
    return yaml.safe_load((CONFIG_DIR / "demo.yaml").read_text(encoding="utf-8"))


@lru_cache
def answers() -> dict:
    """Verified answers to common questions (amounts, payment day, how to apply...), each with its source and date."""
    path = CONFIG_DIR / "answers.yaml"
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}
