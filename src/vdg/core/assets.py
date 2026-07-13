from __future__ import annotations

from typing import Any

from vdg.profiles.loader import BrandProfile, ProjectPack


class AssetResolutionError(ValueError):
    pass


def resolve_asset_manifest(profile: BrandProfile, candidate: dict[str, Any], project: ProjectPack | None = None) -> dict[str, Any]:
    """Resolve the smallest authoritative upload set; never invent missing assets."""
    assets: list[dict[str, Any]] = []
    canonical = profile.config.get("canonical_assets", [])
    if not canonical:
        raise AssetResolutionError(f"Profile {profile.global_brand_id} has no canonical_assets")
    primary = canonical[0]
    assets.append({"asset_id": primary["asset_id"], "role": primary.get("role", ["character_identity"]), "required": True, "authority_scope": ["character_identity"], "source_path": primary["path"]})
    requested = candidate.get("asset_plan", [])
    for asset_id in requested:
        if asset_id == primary["asset_id"]:
            continue
        match = next((item for item in canonical if item["asset_id"] == asset_id), None)
        if match is not None:
            assets.append({"asset_id": asset_id, "role": match.get("role", ["rendering"]), "required": False, "authority_scope": match.get("authority_scope", ["rendering"]), "source_path": match["path"]})
            continue
        if project and asset_id in project.assets:
            item = project.assets[asset_id]
            assets.append({"asset_id": asset_id, "role": [item["asset_type"].lower()], "required": True, "authority_scope": ["project_identity"], "source_path": str(project.root / item["source_of_truth"])})
            continue
        raise AssetResolutionError(f"Requested asset is not approved: {asset_id}")
    if len(assets) > 3:
        raise AssetResolutionError("Asset manifest exceeds the maximum of three references")
    return {"version": "1.0.0", "assets": assets}
