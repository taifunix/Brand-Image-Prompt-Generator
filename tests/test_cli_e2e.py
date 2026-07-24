from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from vdg.cli import app
from vdg.adapters.codex_cli import CodexCliError


def test_compile_writes_valid_english_decision_card(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles" / "NAVIGATOR"
    profiles.mkdir(parents=True)
    (profiles / "profile.yaml").write_text(
        "version: '1.0.0'\nglobal_brand_id: NAVIGATOR\ndisplay_name: Navigator\n"
        "chatgpt_project_name: Navigator Visuals\nproject_sources_preloaded: true\ncanonical_assets:\n"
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
    assert "## Active Project Sources (already uploaded)" in card
    assert "character.png" in card
    assert "## Prompt" in card
    assert "The useful part is the notebook" not in card


def test_record_feedback_creates_manual_calibration_record(tmp_path):
    result = CliRunner().invoke(app, ["record-feedback", "--run", "run-1", "--verdict", "IMAGE_REJECTED", "--note", "too much text", "--feedback-root", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "IMAGE_REJECTED" in (tmp_path / "run-1.json").read_text(encoding="utf-8")


def test_accepted_series_feedback_updates_only_the_series_state(tmp_path):
    run_dir = tmp_path / "runs" / "run-1"
    run_dir.mkdir(parents=True)
    (run_dir / "trace.json").write_text('{"route":{"integration_mode":"SPONSORED_SERIES","project_id":"DEMO"},"winner":{"central_metaphor":"route","primary_action":"point"}}', encoding="utf-8")
    state = tmp_path / "state.json"
    result = CliRunner().invoke(app, ["record-feedback", "--run", str(run_dir), "--verdict", "IMAGE_ACCEPTED", "--series-state", str(state), "--feedback-root", str(tmp_path / "feedback")])
    assert result.exit_code == 0, result.output
    assert '"primary_action": "point"' in state.read_text(encoding="utf-8")


def test_compile_debug_writes_trace_with_route(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles" / "NAVIGATOR"
    profiles.mkdir(parents=True)
    (profiles / "profile.yaml").write_text("version: '1.0.0'\nglobal_brand_id: NAVIGATOR\ndisplay_name: Navigator\nchatgpt_project_name: Navigator Visuals\ncanonical_assets:\n  - asset_id: REF_NAV\n    path: character.png\n    role: identity\n", encoding="utf-8")
    post = tmp_path / "post.txt"
    post.write_text("Useful tools win.", encoding="utf-8")
    monkeypatch.setenv("VDG_FIXTURE_LLM", "1")
    result = CliRunner().invoke(app, ["compile", "--brand", "NAVIGATOR", "--profiles-root", str(tmp_path / "profiles"), "--post-file", str(post), "--output", str(tmp_path / "card.md"), "--runs-root", str(tmp_path / "runs")])
    assert result.exit_code == 0, result.output
    trace = next((tmp_path / "runs").glob("*/trace.json"))
    assert '"integration_mode": "ORGANIC"' in trace.read_text(encoding="utf-8")


def test_compile_edit_writes_a_frozen_edit_packet(tmp_path):
    output = tmp_path / "edit-packet.json"
    result = CliRunner().invoke(app, ["compile-edit", "--source-image", "source.png", "--change", "remove a small glare", "--preserve", "composition", "--output", str(output)])
    assert result.exit_code == 0, result.output
    assert "IMAGE_EDIT_PACKET_READY" in result.output
    assert "composition" in output.read_text(encoding="utf-8")


def test_compile_reports_provider_unavailability_without_traceback(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles" / "NAVIGATOR"
    profiles.mkdir(parents=True)
    (profiles / "profile.yaml").write_text("global_brand_id: NAVIGATOR\ndisplay_name: Navigator\nchatgpt_project_name: Navigator\ncanonical_assets:\n  - asset_id: ref\n    path: ref.png\n", encoding="utf-8")
    post = tmp_path / "post.txt"
    post.write_text("Useful tools win.", encoding="utf-8")
    class Unavailable:
        def analyze(self, _: str):
            raise CodexCliError("network unavailable")
    monkeypatch.delenv("VDG_FIXTURE_LLM", raising=False)
    monkeypatch.setattr("vdg.cli._llm", lambda _: Unavailable())
    result = CliRunner().invoke(app, ["compile", "--brand", "NAVIGATOR", "--profiles-root", str(tmp_path / "profiles"), "--post-file", str(post), "--output", str(tmp_path / "card.md")])
    assert result.exit_code != 0
    assert "PROVIDER_UNAVAILABLE" in result.output


def test_manual_prompt_worker_is_exposed_as_a_separate_cli_command():
    result = CliRunner().invoke(app, ["manual-prompt-worker", "--help"])

    assert result.exit_code == 0, result.output
    assert "manual" in result.output.lower()
    assert "--once" in result.output


def test_no_valid_concept_writes_diagnostic_trace(tmp_path, monkeypatch):
    profiles = tmp_path / "profiles" / "NAVIGATOR"
    profiles.mkdir(parents=True)
    (profiles / "profile.yaml").write_text("global_brand_id: NAVIGATOR\ndisplay_name: Navigator\nchatgpt_project_name: Navigator\ncanonical_assets:\n  - asset_id: ref\n    path: ref.png\n", encoding="utf-8")
    post = tmp_path / "post.txt"
    post.write_text("Useful tools win.", encoding="utf-8")
    class InvalidCandidateLlm:
        def analyze(self, _: str): return {"visual_thesis": "The viewer should instantly understand that useful tools win."}
        def candidates(self, _: dict): return [{"candidate_id": str(index), "scores": {}} for index in range(3)]
    monkeypatch.setattr("vdg.cli._llm", lambda _: InvalidCandidateLlm())
    runs = tmp_path / "runs"
    result = CliRunner().invoke(app, ["compile", "--brand", "NAVIGATOR", "--profiles-root", str(tmp_path / "profiles"), "--post-file", str(post), "--output", str(tmp_path / "card.md"), "--runs-root", str(runs)])
    assert result.exit_code != 0
    trace = next(runs.glob("*/trace.json")).read_text(encoding="utf-8")
    assert '"status": "NO_VALID_CONCEPT"' in trace
