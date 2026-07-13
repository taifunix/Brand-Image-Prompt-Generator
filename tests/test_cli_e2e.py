from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from vdg.cli import app


def test_compile_writes_valid_english_decision_card(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles" / "NAVIGATOR"
    profiles.mkdir(parents=True)
    (profiles / "profile.yaml").write_text(
        "version: '1.0.0'\nglobal_brand_id: NAVIGATOR\ndisplay_name: Navigator\n"
        "chatgpt_project_name: Navigator Visuals\ncanonical_assets:\n"
        "  - asset_id: REF_NAVIGATOR_CHARACTER\n    path: character.png\n    role: identity\n",
        encoding="utf-8",
    )
    post = tmp_path / "post.txt"
    post.write_text("The useful part is the notebook, not the AI.", encoding="utf-8")
    output = tmp_path / "decision-card.md"
    monkeypatch.setenv("VDG_FIXTURE_LLM", "1")

    result = CliRunner().invoke(app, ["compile", "--brand", "NAVIGATOR", "--profiles-root", str(tmp_path / "profiles"), "--post-file", str(post), "--output", str(output)])

    assert result.exit_code == 0, result.output
    card = output.read_text(encoding="utf-8")
    assert "# Decision Card" in card
    assert "## Target ChatGPT Project" in card
    assert "Navigator Visuals" in card
    assert "## Upload exactly these files" in card
    assert "character.png" in card
    assert "## Prompt" in card
    assert "The useful part is the notebook" not in card


def test_record_feedback_creates_manual_calibration_record(tmp_path):
    result = CliRunner().invoke(app, ["record-feedback", "--run", "run-1", "--verdict", "IMAGE_REJECTED", "--note", "too much text", "--feedback-root", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "IMAGE_REJECTED" in (tmp_path / "run-1.json").read_text(encoding="utf-8")


def test_compile_debug_writes_trace_with_route(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles" / "NAVIGATOR"
    profiles.mkdir(parents=True)
    (profiles / "profile.yaml").write_text("version: '1.0.0'\nglobal_brand_id: NAVIGATOR\ndisplay_name: Navigator\nchatgpt_project_name: Navigator Visuals\n", encoding="utf-8")
    post = tmp_path / "post.txt"
    post.write_text("[SPONSORED]\nProject: Demo\n\nUseful tools win.", encoding="utf-8")
    monkeypatch.setenv("VDG_FIXTURE_LLM", "1")
    result = CliRunner().invoke(app, ["compile", "--brand", "NAVIGATOR", "--profiles-root", str(tmp_path / "profiles"), "--post-file", str(post), "--output", str(tmp_path / "card.md"), "--runs-root", str(tmp_path / "runs")])
    assert result.exit_code == 0, result.output
    trace = next((tmp_path / "runs").glob("*/trace.json"))
    assert '"integration_mode": "SPONSORED"' in trace.read_text(encoding="utf-8")
