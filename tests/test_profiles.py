from __future__ import annotations

import pytest

from vdg.profiles.loader import ProfileError, load_profile, normalize_project_id


def test_normalize_project_id():
    assert normalize_project_id("Sleepagotchi beta") == "SLEEPAGOTCHI_BETA"


def test_load_profile_rejects_brand_mismatch(tmp_path):
    profile = tmp_path / "NAVIGATOR"
    profile.mkdir()
    (profile / "profile.yaml").write_text(
        "version: '1.0.0'\nglobal_brand_id: OTHER\ndisplay_name: Other\n"
        "chatgpt_project_name: Other\n",
        encoding="utf-8",
    )
    with pytest.raises(ProfileError, match="does not match"):
        load_profile(tmp_path, "NAVIGATOR")
