from __future__ import annotations

import json

from vdg.adapters.codex_cli import CodexCliAdapter
from vdg.adapters.llm import CodexWorkflowLlm


def test_codex_adapter_writes_schema_and_parses_last_message(tmp_path, monkeypatch):
    captured: dict[str, object] = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        schema_file = command[command.index("--output-schema") + 1]
        assert json.loads(open(schema_file, encoding="utf-8").read())["type"] == "object"
        output_file = command[command.index("--output-last-message") + 1]
        open(output_file, "w", encoding="utf-8").write('{"status":"PASS"}')
        return type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr("vdg.adapters.codex_cli.subprocess.run", fake_run)
    adapter = CodexCliAdapter(work_dir=tmp_path)

    assert adapter.generate({"type": "object"}, "review this") == {"status": "PASS"}
    assert "codex" in captured["command"]
    assert "--ephemeral" in captured["command"]
    assert "--skip-git-repo-check" in captured["command"]
    assert captured["command"][captured["command"].index("--cd") + 1] == str(captured["kwargs"]["cwd"])


def test_codex_adapter_caps_stage_timeout_at_the_job_deadline(tmp_path, monkeypatch):
    captured: dict[str, object] = {}

    def fake_run(command, **kwargs):
        captured["timeout"] = kwargs["timeout"]
        output_file = command[command.index("--output-last-message") + 1]
        open(output_file, "w", encoding="utf-8").write('{"status":"PASS"}')
        return type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr("vdg.adapters.codex_cli.subprocess.run", fake_run)
    monkeypatch.setattr("vdg.adapters.codex_cli.time.monotonic", lambda: 100.0)
    adapter = CodexCliAdapter(work_dir=tmp_path, timeout_seconds=180, deadline=101.0)
    assert adapter.generate({"type": "object"}, "review") == {"status": "PASS"}
    assert captured["timeout"] == 1.0


def test_candidate_schema_is_strict_for_codex_structured_output():
    class CapturingAdapter:
        def generate(self, schema, prompt):
            assert schema["properties"]["candidates"]["items"]["additionalProperties"] is False
            assert schema["properties"]["candidates"]["items"]["properties"]["support_cluster"]["type"] == "string"
            text_plan = schema["properties"]["candidates"]["items"]["properties"]["text_plan"]
            assert set(text_plan["required"]) == set(text_plan["properties"])
            return {"candidates": []}
    assert CodexWorkflowLlm(CapturingAdapter()).candidates({}) == []


def test_candidate_prompt_receives_only_approved_asset_ids():
    class CapturingAdapter:
        def generate(self, schema, prompt):
            assert '"approved_asset_ids": ["REF_NAVIGATOR"]' in prompt
            return {"candidates": []}
    CodexWorkflowLlm(CapturingAdapter()).candidates({"approved_asset_ids": ["REF_NAVIGATOR"]})
