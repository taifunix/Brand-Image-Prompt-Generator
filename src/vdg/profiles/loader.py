from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from vdg.contracts.schema import SchemaValidationError, validate_json_schema


class ProfileError(ValueError):
    """Raised for missing, invalid, or cross-brand profile configuration."""


@dataclass(frozen=True)
class BrandProfile:
    global_brand_id: str
    display_name: str
    chatgpt_project_name: str
    root: Path
    config: dict[str, Any]


@dataclass(frozen=True)
class ProjectPack:
    project_id: str
    root: Path
    brief: dict[str, Any]
    assets: dict[str, dict[str, Any]]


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
    instructions = config.get("chatgpt_project_instructions")
    if instructions is not None:
        if not isinstance(instructions, str) or not (path.parent / instructions).is_file():
            raise ProfileError(f"Profile {requested} declares a missing Project Instructions file: {instructions}")
    sources = config.get("project_source_assets")
    if sources is not None:
        if not isinstance(sources, list) or not all(isinstance(source, str) for source in sources):
            raise ProfileError(f"Profile {requested} project_source_assets must be a list of file paths")
        for source in sources:
            source_path = Path(source)
            resolved = source_path if source_path.is_absolute() else path.parent / source_path
            if not resolved.is_file():
                raise ProfileError(f"Profile {requested} declares a missing Project Source file: {source}")
    helper_assets = config.get("helper_assets")
    if helper_assets is not None:
        if not isinstance(helper_assets, dict) or not all(isinstance(helper, str) and isinstance(asset_id, str) for helper, asset_id in helper_assets.items()):
            raise ProfileError(f"Profile {requested} helper_assets must map helper IDs to canonical asset IDs")
        canonical_assets = config.get("canonical_assets", [])
        canonical_ids = {
            asset.get("asset_id") for asset in canonical_assets
            if isinstance(asset, dict) and isinstance(asset.get("asset_id"), str)
        }
        missing = sorted(set(helper_assets.values()) - canonical_ids)
        if missing:
            raise ProfileError(f"Profile {requested} helper_assets reference unknown canonical asset IDs: {missing}")
    return BrandProfile(actual, config["display_name"], config["chatgpt_project_name"], path.parent, config)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = __import__("json").loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ProfileError(f"Missing project pack file: {path}") from error
    except (OSError, ValueError) as error:
        raise ProfileError(f"Invalid JSON at {path}: {error}") from error
    if not isinstance(data, dict):
        raise ProfileError(f"Invalid JSON at {path}: expected object")
    return data


def _read_pack_file(root: Path, stem: str) -> dict[str, Any]:
    json_path, yaml_path = root / f"{stem}.json", root / f"{stem}.yaml"
    if json_path.exists():
        return _read_json(json_path)
    if yaml_path.exists():
        try:
            data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            raise ProfileError(f"Invalid YAML at {yaml_path}: {error}") from error
        if not isinstance(data, dict):
            raise ProfileError(f"Invalid YAML at {yaml_path}: expected mapping")
        return data
    raise ProfileError(f"Missing project pack file: {json_path} or {yaml_path}")


def _project_brief_schema() -> dict[str, Any]:
    return {
        "type": "object", "required": ["version", "project_id", "fit_level", "role_in_navigator_world", "core_visual_assets", "must_preserve", "may_adapt", "must_not", "default_visual_bridge", "default_project_weight", "default_format", "series_continuity_locks"],
        "properties": {
            "version": {"const": "2.0.0"}, "project_id": {"type": "string", "pattern": "^[A-Z0-9_]+$"},
            "fit_level": {"enum": ["NATIVE", "ADJACENT", "DISTANT"]}, "role_in_navigator_world": {"type": "string"},
            "core_visual_assets": {"type": "array", "items": {"type": "string"}}, "must_preserve": {"type": "array", "items": {"type": "string"}},
            "may_adapt": {"type": "array", "items": {"type": "string"}}, "must_not": {"type": "array", "items": {"type": "string"}},
            "default_visual_bridge": {"type": "string"}, "default_project_weight": {"type": "object", "required": ["area", "contrast", "semantic_centrality", "brand_identifiers"], "properties": {key: {"type": "integer", "minimum": 0, "maximum": 100} for key in ("area", "contrast", "semantic_centrality", "brand_identifiers")}, "additionalProperties": False},
            "default_format": {"enum": ["4:5", "1:1", "16:9"]}, "series_continuity_locks": {"type": "array", "items": {"type": "string"}}, "approved_claim_sources": {"type": "array", "items": {"type": "string"}},
        }, "additionalProperties": False,
    }


def _asset_index_schema() -> dict[str, Any]:
    return {"type": "object", "required": ["version", "project_id", "assets"], "properties": {"version": {"const": "1.0.0"}, "project_id": {"type": "string", "pattern": "^[A-Z0-9_]+$"}, "assets": {"type": "array", "items": {"type": "object", "required": ["asset_id", "asset_type", "source_of_truth", "allowed_uses"], "properties": {"asset_id": {"type": "string"}, "asset_type": {"enum": ["LOGO", "WORDMARK", "MASCOT", "UI", "PRODUCT_OBJECT", "PALETTE", "ENVIRONMENT"]}, "source_of_truth": {"type": "string"}, "allowed_uses": {"type": "array", "items": {"type": "string"}}, "must_preserve": {"type": "array", "items": {"type": "string"}}, "may_adapt": {"type": "array", "items": {"type": "string"}}, "must_not": {"type": "array", "items": {"type": "string"}}}, "additionalProperties": False}}}, "additionalProperties": False}


def load_project_pack(profile: BrandProfile, project_id: str) -> ProjectPack:
    project = normalize_project_id(project_id)
    root = profile.root / "projects" / project
    brief = _read_pack_file(root, "project-brief")
    index = _read_pack_file(root, "asset-index")
    try:
        validate_json_schema(_project_brief_schema(), brief)
        validate_json_schema(_asset_index_schema(), index)
    except SchemaValidationError as error:
        raise ProfileError(f"Invalid project pack {project}: {error}") from error
    if brief["project_id"] != project or index["project_id"] != project:
        raise ProfileError(f"Project pack IDs must match directory name: {project}")
    assets = {asset["asset_id"]: asset for asset in index["assets"]}
    if len(assets) != len(index["assets"]):
        raise ProfileError(f"Project pack {project} contains duplicate asset_id")
    missing = set(brief["core_visual_assets"]) - assets.keys()
    if missing:
        raise ProfileError(f"Project pack {project} missing indexed core assets: {sorted(missing)}")
    return ProjectPack(project, root, brief, assets)
