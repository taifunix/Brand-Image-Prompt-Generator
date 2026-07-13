from __future__ import annotations

import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any


class CodexCliError(RuntimeError):
    """Raised when Codex CLI cannot produce a structured response."""


class CodexCliAdapter:
    """Minimal, provider-independent boundary over `codex exec`."""

    def __init__(self, work_dir: Path, executable: str = "codex", timeout_seconds: int = 180, deadline: float | None = None):
        self.work_dir = work_dir
        self.executable = executable
        self.timeout_seconds = timeout_seconds
        self.deadline = deadline

    def generate(self, schema: dict[str, Any], prompt: str) -> dict[str, Any]:
        self.work_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.work_dir) as directory:
            # Each semantic stage starts a new, disposable Codex workspace.
            # No previous post, response, session identifier, or run trace is
            # supplied to the process; only this stage's explicit prompt and
            # JSON schema are visible.
            temp = Path(directory).resolve()
            schema_path = temp / "response.schema.json"
            output_path = temp / "response.json"
            schema_path.write_text(json.dumps(schema), encoding="utf-8")
            command = [self.executable, "exec", "--ephemeral", "--skip-git-repo-check", "--cd", str(temp), "--output-schema", str(schema_path), "--output-last-message", str(output_path), prompt]
            timeout = self.timeout_seconds
            if self.deadline is not None:
                remaining = self.deadline - time.monotonic()
                if remaining <= 0:
                    raise CodexCliError("generation deadline exceeded")
                timeout = min(timeout, remaining)
            try:
                result = subprocess.run(command, cwd=temp, text=True, capture_output=True, timeout=timeout, check=False)
            except subprocess.TimeoutExpired as error:
                raise CodexCliError("generation deadline exceeded") from error
            if result.returncode != 0:
                raise CodexCliError(f"Codex CLI failed ({result.returncode}): {result.stderr.strip()}")
            try:
                return json.loads(output_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise CodexCliError("Codex CLI did not return valid JSON") from error
