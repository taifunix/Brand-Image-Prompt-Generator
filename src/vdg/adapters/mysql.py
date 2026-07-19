from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

PROCESSING_TIMEOUT_SECONDS = 900
PROCESSING_TIMEOUT_MINUTES = PROCESSING_TIMEOUT_SECONDS // 60


class MySqlAdapterError(RuntimeError):
    """Safe MySQL configuration or contract error; never include credentials."""


def load_local_env(path: Path) -> None:
    """Load a small local .env file without overriding real process variables."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class MySqlConfig:
    host: str
    user: str
    password: str = field(repr=False)
    database: str = "twitter_posting_studio"
    port: int = 3306

    @classmethod
    def from_environment(cls, env_file: Path = Path(".env")) -> "MySqlConfig":
        load_local_env(env_file)
        host = os.environ.get("MY_SQL_IP", "").strip()
        user = os.environ.get("MY_SQL_LOGIN", "").strip()
        password = os.environ.get("MY_SQL_PASSWORD", "")
        database = os.environ.get("MY_SQL_DATABASE", "twitter_posting_studio").strip()
        raw_port = os.environ.get("MY_SQL_PORT", "3306")
        if not host or not user or not password or not database:
            raise MySqlAdapterError("MySQL configuration requires MY_SQL_IP, MY_SQL_LOGIN, and MY_SQL_PASSWORD")
        try:
            port = int(raw_port)
        except ValueError as error:
            raise MySqlAdapterError("MY_SQL_PORT must be an integer") from error
        return cls(host=host, user=user, password=password, database=database, port=port)


@dataclass(frozen=True)
class ExternalPromptJob:
    final_post_id: int
    final_text: str
    globalbd_id: str
    visual_integration_mode: str | None
    visual_project_id: str | None


class MySqlPromptRepository:
    """Narrow repository for the TwitterStudio external prompt contract only."""

    def __init__(self, connection: Any):
        self.connection = connection

    @classmethod
    def connect(cls, config: MySqlConfig) -> "MySqlPromptRepository":
        try:
            import pymysql
            from pymysql.cursors import DictCursor
        except ImportError as error:
            raise MySqlAdapterError("PyMySQL is not installed") from error
        try:
            connection = pymysql.connect(host=config.host, port=config.port, user=config.user, password=config.password, database=config.database, charset="utf8mb4", cursorclass=DictCursor, autocommit=True, connect_timeout=10, read_timeout=30, write_timeout=30)
        except Exception as error:
            raise MySqlAdapterError("Unable to connect to MySQL") from error
        return cls(connection)

    def close(self) -> None:
        self.connection.close()

    def pending(self, limit: int) -> list[ExternalPromptJob]:
        with self.connection.cursor() as cursor:
            cursor.execute("""SELECT id AS final_post_id, final_text, globalbd_id, visual_integration_mode, visual_project_id
FROM twitter_posting_studio.content_final_posts
WHERE external_text_prompt_status = 'PENDING'
ORDER BY external_text_prompt_requested_at ASC, id ASC
LIMIT %s""", (limit,))
            rows = cursor.fetchall()
        return [self._job(row) for row in rows]

    def claim(self, final_post_id: int) -> bool:
        return self._update("""UPDATE twitter_posting_studio.content_final_posts
SET external_text_prompt_status = 'PROCESSING', external_text_prompt_error = NULL, updated_at = CURRENT_TIMESTAMP
WHERE id = %s AND external_text_prompt_status = 'PENDING'""", (final_post_id,))

    def claimed_job(self, final_post_id: int) -> ExternalPromptJob | None:
        with self.connection.cursor() as cursor:
            cursor.execute("""SELECT id AS final_post_id, final_text, globalbd_id, visual_integration_mode, visual_project_id
FROM twitter_posting_studio.content_final_posts
WHERE id = %s AND external_text_prompt_status = 'PROCESSING'""", (final_post_id,))
            row = cursor.fetchone()
        return self._job(row) if row else None

    def touch_processing(self, final_post_id: int) -> bool:
        return self._update("""UPDATE twitter_posting_studio.content_final_posts
SET updated_at = CURRENT_TIMESTAMP
WHERE id = %s AND external_text_prompt_status = 'PROCESSING'""", (final_post_id,))

    def ready(self, final_post_id: int, prompt: str) -> bool:
        return self._update("""UPDATE twitter_posting_studio.content_final_posts
SET external_text_prompt = %s, external_text_prompt_status = 'READY', external_text_prompt_ready_at = CURRENT_TIMESTAMP,
    external_text_prompt_error = NULL, updated_at = CURRENT_TIMESTAMP
WHERE id = %s AND external_text_prompt_status = 'PROCESSING'""", (prompt, final_post_id))

    def error(self, final_post_id: int, message: str) -> bool:
        safe = message.replace("\n", " ").strip()[:500] or "VDG generation failed"
        return self._update("""UPDATE twitter_posting_studio.content_final_posts
SET external_text_prompt_status = 'ERROR', external_text_prompt_error = %s, updated_at = CURRENT_TIMESTAMP
WHERE id = %s AND external_text_prompt_status = 'PROCESSING'""", (safe, final_post_id))

    def fail_stale(self) -> int:
        with self.connection.cursor() as cursor:
            cursor.execute(f"""UPDATE twitter_posting_studio.content_final_posts
SET external_text_prompt_status = 'ERROR', external_text_prompt_error = 'VDG timeout after {PROCESSING_TIMEOUT_MINUTES} minutes', updated_at = CURRENT_TIMESTAMP
WHERE external_text_prompt_status = 'PROCESSING'
  AND updated_at < DATE_SUB(CURRENT_TIMESTAMP, INTERVAL {PROCESSING_TIMEOUT_MINUTES} MINUTE)""")
            changed = cursor.rowcount
        self.connection.commit()
        return int(changed)

    def _update(self, sql: str, parameters: tuple[Any, ...]) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute(sql, parameters)
            changed = cursor.rowcount
        self.connection.commit()
        return changed == 1

    @staticmethod
    def _job(row: dict[str, Any]) -> ExternalPromptJob:
        try:
            final_post_id = int(row["final_post_id"])
            final_text = str(row["final_text"] or "").strip()
            globalbd_id = str(row["globalbd_id"] or "").strip()
        except (KeyError, TypeError, ValueError) as error:
            raise MySqlAdapterError("MySQL job row is missing required fields") from error
        if not final_text or not globalbd_id:
            raise MySqlAdapterError("MySQL job requires final_text and globalbd_id")
        return ExternalPromptJob(final_post_id, final_text, globalbd_id, row.get("visual_integration_mode"), row.get("visual_project_id"))


@dataclass(frozen=True)
class PollResult:
    claimed: int = 0
    ready: int = 0
    errors: int = 0


class ExternalPromptPoller:
    def __init__(self, repository: MySqlPromptRepository, compiler: Callable[[ExternalPromptJob], str], retries: int = 3, sleep: Callable[[float], None] = time.sleep):
        self.repository, self.compiler, self.retries, self.sleep = repository, compiler, retries, sleep

    def run_once(self, batch_size: int) -> PollResult:
        claimed = ready = errors = 0
        for listed in self.repository.pending(batch_size):
            if not self.repository.claim(listed.final_post_id):
                continue
            claimed += 1
            job = self.repository.claimed_job(listed.final_post_id)
            if job is None:
                continue
            try:
                prompt = self._compile(job)
                if not prompt.strip():
                    raise MySqlAdapterError("VDG produced an empty external prompt")
                if self.repository.ready(job.final_post_id, prompt):
                    ready += 1
            except Exception as error:
                if self.repository.error(job.final_post_id, self._safe_error(error)):
                    errors += 1
        return PollResult(claimed, ready, errors)

    def _compile(self, job: ExternalPromptJob) -> str:
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                self.repository.touch_processing(job.final_post_id)
                return self.compiler(job)
            except Exception as error:  # Retry policy deliberately hides provider payloads.
                last_error = error
                if attempt + 1 < self.retries:
                    self.sleep(float(2**attempt))
        raise last_error or MySqlAdapterError("VDG generation failed")

    @staticmethod
    def _safe_error(error: Exception) -> str:
        if "deadline exceeded" in str(error).lower():
            return f"VDG_TIMEOUT_{PROCESSING_TIMEOUT_MINUTES}_MINUTES"
        if isinstance(error, MySqlAdapterError):
            return str(error)
        name = type(error).__name__.upper()
        return f"VDG_{name}"[:500]
