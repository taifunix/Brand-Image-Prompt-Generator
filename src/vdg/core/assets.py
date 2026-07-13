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
    def append_canonical(item: dict[str, Any], *, required: bool) -> None:
        """Append an approved canonical reference once, retaining prompt metadata."""
        if any(asset["asset_id"] == item["asset_id"] for asset in assets):
            return
        resolved = {
            "asset_id": item["asset_id"],
            "role": item.get("role", ["rendering"]),
            "required": required,
            "authority_scope": item.get("authority_scope", ["rendering"]),
            "source_path": item["path"],
        }
        if "prompt_reference" in item:
            resolved["prompt_reference"] = item["prompt_reference"]
        assets.append(resolved)

    primary = canonical[0]
    append_canonical(primary, required=True)

    # A named helper is an identity-bearing character, not merely a label.  A
    # profile that declares helper_assets must map the helper to its dedicated
    # canonical sheet, so the renderer can use a concrete filename.
    helper = candidate.get("helper")
    helper_assets = profile.config.get("helper_assets", {})
    if helper and helper_assets:
        helper_asset_id = helper_assets.get(helper)
        if not isinstance(helper_asset_id, str):
            raise AssetResolutionError(f"Profile {profile.global_brand_id} has no reference asset for helper: {helper}")
        helper_asset = next((item for item in canonical if item["asset_id"] == helper_asset_id), None)
        if helper_asset is None:
            raise AssetResolutionError(f"Helper {helper} maps to an unapproved canonical asset: {helper_asset_id}")
        append_canonical(helper_asset, required=True)
    requested = candidate.get("asset_plan", [])
    for asset_id in requested:
        if asset_id == primary["asset_id"]:
            continue
        match = next((item for item in canonical if item["asset_id"] == asset_id), None)
        if match is not None:
            append_canonical(match, required=False)
            continue
        if project and asset_id in project.assets:
            item = project.assets[asset_id]
            assets.append({"asset_id": asset_id, "role": [item["asset_type"].lower()], "required": True, "authority_scope": ["project_identity"], "source_path": str(project.root / item["source_of_truth"])})
            continue
        raise AssetResolutionError(f"Requested asset is not approved: {asset_id}")
    if len(assets) > 3:
        raise AssetResolutionError("Asset manifest exceeds the maximum of three references")
    return {"version": "1.0.0", "assets": assets}
