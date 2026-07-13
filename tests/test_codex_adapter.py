from __future__ import annotations

import json

from vdg.adapters.codex_cli import CodexCliAdapter


def test_codex_adapter_writes_schema_and_parses_last_message(tmp_path, monkeypatch):
    captured: dict[str, object] = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        schema_file = command[command.index("--output-schema") + 1]
        assert json.loads(open(schema_file, encoding="utf-8").read())["type"] == "object"
        output_file = command[command.index("--output-last-message") + 1]
        open(output_file, "w", encoding="utf-8").write('{"status":"PASS"}')
        return type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr("vdg.adapters.codex_cli.subprocess.run", fake_run)
    adapter = CodexCliAdapter(work_dir=tmp_path)

    assert adapter.generate({"type": "object"}, "review this") == {"status": "PASS"}
    assert "codex" in captured["command"]
