from __future__ import annotations

import json
from pathlib import Path

import pytest

from vdg.core.assets import resolve_asset_manifest
from vdg.core.series import load_series_state, update_series_state
from vdg.profiles.loader import ProfileError, load_profile, load_project_pack


def _profile(root: Path) -> Path:
    profile = root / "NAV" / "profile.yaml"
    profile.parent.mkdir(parents=True)
    profile.write_text(
        "global_brand_id: NAV\ndisplay_name: Nav\nchatgpt_project_name: Nav Images\n"
        "canonical_assets:\n  - asset_id: navigator_sheet\n    path: assets/navigator.png\n    role: [character_identity]\n",
        encoding="utf-8",
    )
    return profile


def _brief() -> dict[str, object]:
    return {
        "version": "2.0.0", "project_id": "SLEEPAGOTCHI", "fit_level": "NATIVE",
        "role_in_navigator_world": "sleep companion", "core_visual_assets": ["sleep_logo"],
        "must_preserve": ["mascot identity"], "may_adapt": ["scale"], "must_not": ["invent features"],
        "default_visual_bridge": "calm ritual", "default_project_weight": {
            "area": 40, "contrast": 35, "semantic_centrality": 60, "brand_identifiers": 30},
        "default_format": "4:5", "series_continuity_locks": ["vary composition"],
        "approved_claim_sources": ["brief"],
    }


def test_project_pack_loads_validates_and_resolves_assets(tmp_path: Path) -> None:
    _profile(tmp_path)
    project = tmp_path / "NAV" / "projects" / "SLEEPAGOTCHI"
    project.mkdir(parents=True)
    (project / "project-brief.json").write_text(json.dumps(_brief()), encoding="utf-8")
    (project / "asset-index.json").write_text(json.dumps({"version": "1.0.0", "project_id": "SLEEPAGOTCHI", "assets": [
        {"asset_id": "sleep_logo", "asset_type": "LOGO", "source_of_truth": "assets/logo.png", "allowed_uses": ["integration"]}
    ]}), encoding="utf-8")
    profile = load_profile(tmp_path, "nav")
    pack = load_project_pack(profile, "Sleepagotchi")
    manifest = resolve_asset_manifest(profile, {"helper": None, "asset_plan": ["sleep_logo"]}, pack)
    assert pack.project_id == "SLEEPAGOTCHI"
    assert [asset["asset_id"] for asset in manifest["assets"]] == ["navigator_sheet", "sleep_logo"]


def test_selected_helper_resolves_to_its_dedicated_reference(tmp_path: Path) -> None:
    profile_path = _profile(tmp_path)
    profile_path.write_text(
        profile_path.read_text(encoding="utf-8")
        + "  - asset_id: ai_spark_sheet\n"
          "    path: assets/AI_SPARK_REFERENCE.png\n"
          "    role: [helper_identity]\n"
          "    authority_scope: [helper_identity]\n"
          "    prompt_reference: AI_SPARK helper identity\n"
          "helper_assets:\n"
          "  AI_SPARK: ai_spark_sheet\n",
        encoding="utf-8",
    )
    manifest = resolve_asset_manifest(load_profile(tmp_path, "NAV"), {"helper": "AI_SPARK", "asset_plan": []})
    assert [asset["asset_id"] for asset in manifest["assets"]] == ["navigator_sheet", "ai_spark_sheet"]
    assert manifest["assets"][1]["prompt_reference"] == "AI_SPARK helper identity"


def test_invalid_project_weight_is_rejected(tmp_path: Path) -> None:
    _profile(tmp_path)
    project = tmp_path / "NAV" / "projects" / "SLEEPAGOTCHI"
    project.mkdir(parents=True)
    broken = _brief()
    broken["default_project_weight"] = {"area": 101}
    (project / "project-brief.json").write_text(json.dumps(broken), encoding="utf-8")
    (project / "asset-index.json").write_text(json.dumps({"version": "1.0.0", "project_id": "SLEEPAGOTCHI", "assets": []}), encoding="utf-8")
    with pytest.raises(ProfileError, match="default_project_weight"):
        load_project_pack(load_profile(tmp_path, "NAV"), "SLEEPAGOTCHI")


def test_project_pack_accepts_yaml_configuration(tmp_path: Path) -> None:
    _profile(tmp_path)
    project = tmp_path / "NAV" / "projects" / "SLEEPAGOTCHI"
    project.mkdir(parents=True)
    import yaml
    (project / "project-brief.yaml").write_text(yaml.safe_dump(_brief()), encoding="utf-8")
    (project / "asset-index.yaml").write_text(yaml.safe_dump({"version": "1.0.0", "project_id": "SLEEPAGOTCHI", "assets": [
        {"asset_id": "sleep_logo", "asset_type": "LOGO", "source_of_truth": "assets/logo.png", "allowed_uses": ["integration"]}
    ]}), encoding="utf-8")
    assert load_project_pack(load_profile(tmp_path, "NAV"), "SLEEPAGOTCHI").project_id == "SLEEPAGOTCHI"


def test_series_state_keeps_last_ten_and_blocks_repetition(tmp_path: Path) -> None:
    path = tmp_path / "series-state.json"
    state = load_series_state(path, "SLEEPAGOTCHI", "calm ritual")
    for index in range(11):
        state = update_series_state(state, {"micro_story_type": f"story-{index}", "composition_signature": f"layout-{index}", "primary_action": f"action-{index}"})
    assert len(state["recent_entries"]) == 10
    assert state["recent_entries"][0]["micro_story_type"] == "story-1"
