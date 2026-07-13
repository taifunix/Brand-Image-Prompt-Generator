from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class ProfileError(ValueError):
    """Raised for missing, invalid, or cross-brand profile configuration."""


@dataclass(frozen=True)
class BrandProfile:
    global_brand_id: str
    display_name: str
    chatgpt_project_name: str
    root: Path
    config: dict[str, Any]


def normalize_project_id(value: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9]+", "_", value.strip()).strip("_")
    return normalized.upper()


def load_profile(profile_root: Path, brand_id: str) -> BrandProfile:
    requested = normalize_project_id(brand_id)
    path = profile_root / requested / "profile.yaml"
    if not path.exists():
        raise ProfileError(f"Unknown brand profile: {requested}")
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ProfileError(f"Invalid profile YAML at {path}: {error}") from error
    if not isinstance(config, dict):
        raise ProfileError(f"Invalid profile YAML at {path}: expected mapping")
    actual = normalize_project_id(str(config.get("global_brand_id", "")))
    if actual != requested:
        raise ProfileError(f"Profile brand {actual} does not match requested {requested}")
    for field in ("display_name", "chatgpt_project_name"):
        if not isinstance(config.get(field), str) or not config[field].strip():
            raise ProfileError(f"Profile {requested} is missing required field: {field}")
    return BrandProfile(actual, config["display_name"], config["chatgpt_project_name"], path.parent, config)
