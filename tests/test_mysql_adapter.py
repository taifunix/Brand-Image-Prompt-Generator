from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from vdg.adapters.mysql import ExternalPromptJob, ExternalPromptPoller, MySqlAdapterError, MySqlConfig


def test_mysql_config_reads_local_env_without_exposing_secret(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("MY_SQL_IP=10.0.0.7\nMY_SQL_LOGIN=worker\nMY_SQL_PASSWORD=not-for-output\n", encoding="utf-8")
    monkeypatch.delenv("MY_SQL_IP", raising=False)
    monkeypatch.delenv("MY_SQL_LOGIN", raising=False)
    monkeypatch.delenv("MY_SQL_PASSWORD", raising=False)
    config = MySqlConfig.from_environment(env_file)
    assert config.host == "10.0.0.7"
    assert config.user == "worker"
    assert config.database == "twitter_posting_studio"
    assert "not-for-output" not in repr(config)


def test_mysql_connection_uses_autocommit_to_see_new_pending_jobs(monkeypatch: pytest.MonkeyPatch) -> None:
    from vdg.adapters.mysql import MySqlPromptRepository

    captured: dict[str, object] = {}

    def connect(**kwargs):
        captured.update(kwargs)
        return _Connection()

    pymysql = types.ModuleType("pymysql")
    pymysql.connect = connect  # type: ignore[attr-defined]
    cursors = types.ModuleType("pymysql.cursors")
    cursors.DictCursor = object  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pymysql", pymysql)
    monkeypatch.setitem(sys.modules, "pymysql.cursors", cursors)

    repository = MySqlPromptRepository.connect(MySqlConfig("db.local", "worker", "secret"))

    assert repository.connection is not None
    assert captured["autocommit"] is True


class _Repository:
    def __init__(self, jobs: list[ExternalPromptJob]):
        self.jobs = jobs
        self.ready_calls: list[tuple[int, str]] = []
        self.error_calls: list[tuple[int, str]] = []
        self.heartbeats: list[int] = []

    def pending(self, _: int) -> list[ExternalPromptJob]:
        return self.jobs

    def claim(self, _: int) -> bool:
        return True

    def claimed_job(self, final_post_id: int) -> ExternalPromptJob:
        return next(job for job in self.jobs if job.final_post_id == final_post_id)

    def ready(self, final_post_id: int, prompt: str) -> bool:
        self.ready_calls.append((final_post_id, prompt))
        return True

    def error(self, final_post_id: int, message: str) -> bool:
        self.error_calls.append((final_post_id, message))
        return True

    def touch_processing(self, final_post_id: int) -> bool:
        self.heartbeats.append(final_post_id)
        return True


class _Cursor:
    def __init__(self, connection):
        self.connection = connection
        self.rowcount = 0

    def __enter__(self): return self
    def __exit__(self, *_): return None
    def execute(self, sql, parameters=None): self.connection.sql = sql
    def fetchall(self): return []
    def fetchone(self): return None


class _Connection:
    def __init__(self): self.sql = ""; self.commits = 0
    def cursor(self): return _Cursor(self)
    def commit(self): self.commits += 1


def test_stale_processing_is_failed_after_fifteen_minutes() -> None:
    from vdg.adapters.mysql import MySqlPromptRepository, PROCESSING_TIMEOUT_SECONDS

    connection = _Connection()
    MySqlPromptRepository(connection).fail_stale()
    assert PROCESSING_TIMEOUT_SECONDS == 900
    assert "INTERVAL 15 MINUTE" in connection.sql
    assert "external_text_prompt_status = 'ERROR'" in connection.sql
    assert connection.commits == 1


def _job() -> ExternalPromptJob:
    return ExternalPromptJob(42, "A final post.", "NAVIGATOR", None, None)


def test_poller_claims_and_writes_complete_prompt() -> None:
    repository = _Repository([_job()])
    result = ExternalPromptPoller(repository, lambda job: f"Prompt for {job.final_post_id}").run_once(10)
    assert result.ready == 1
    assert repository.ready_calls == [(42, "Prompt for 42")]
    assert not repository.error_calls


def test_poller_retries_failed_generation_twice_before_writing_safe_error() -> None:
    repository = _Repository([_job()])
    attempts = 0

    def broken(_: ExternalPromptJob) -> str:
        nonlocal attempts
        attempts += 1
        raise RuntimeError("password=should-never-be-written")

    result = ExternalPromptPoller(repository, broken, sleep=lambda _: None).run_once(10)
    assert attempts == 3
    assert repository.heartbeats == [42, 42, 42]
    assert result.errors == 1
    assert repository.error_calls == [(42, "VDG_RUNTIMEERROR")]


def test_mysql_config_requires_all_credentials(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("MY_SQL_IP", "MY_SQL_LOGIN", "MY_SQL_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(MySqlAdapterError, match="MY_SQL_IP"):
        MySqlConfig.from_environment(tmp_path / "missing.env")


def test_manual_repository_queries_only_the_isolated_manual_queue() -> None:
    from vdg.adapters.mysql import ManualVisualPromptRepository

    connection = _Connection()
    repository = ManualVisualPromptRepository(connection)
    repository.pending(1)

    assert "manual_visual_prompt_requests" in connection.sql
    assert "content_final_posts" not in connection.sql


def test_manual_repository_requires_claim_token_when_marking_ready() -> None:
    from vdg.adapters.mysql import ManualVisualPromptRepository

    connection = _Connection()
    repository = ManualVisualPromptRepository(connection)
    repository.ready(12, "claim-uuid", "Ready prompt")

    assert "request_status = 'PROCESSING'" in connection.sql
    assert "claim_token = %s" in connection.sql


def test_manual_poller_claims_one_manual_job_and_writes_ready_prompt() -> None:
    from vdg.adapters.mysql import ManualVisualPromptJob, ManualVisualPromptPoller

    class Repository:
        def __init__(self) -> None:
            self.job = ManualVisualPromptJob(9, "Manual post", "1502", "ORGANIC", None)
            self.ready_call: tuple[int, str, str] | None = None

        def pending(self, _: int): return [self.job]
        def claim(self, *_): return True
        def claimed_job(self, *_): return self.job
        def touch_processing(self, *_): return True
        def ready(self, request_id, token, prompt):
            self.ready_call = (request_id, token, prompt)
            return True
        def error(self, *_): return True

    repository = Repository()
    result = ManualVisualPromptPoller(repository, lambda job: f"Prompt {job.request_id}").run_once(1)

    assert result.ready == 1
    assert repository.ready_call is not None
    assert repository.ready_call[0] == 9
    assert repository.ready_call[2] == "Prompt 9"
