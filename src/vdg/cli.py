from __future__ import annotations

import os
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import typer

from vdg.adapters.codex_cli import CodexCliAdapter, CodexCliError
from vdg.adapters.llm import CodexWorkflowLlm, FixtureLlm
from vdg.adapters.mysql import ExternalPromptJob, ExternalPromptPoller, ManualVisualPromptJob, ManualVisualPromptPoller, ManualVisualPromptRepository, MySqlAdapterError, MySqlConfig, MySqlPromptRepository, PROCESSING_TIMEOUT_SECONDS
from vdg.core.edit import EditConstraintError, compile_edit_packet
from vdg.core.series import load_series_state, update_series_state, write_series_state
from vdg.handoff.card import extract_render_prompt, write_card
from vdg.pipeline import CompilationError, compile_post
from vdg.profiles.loader import ProfileError, load_profile, load_project_pack, normalize_project_id

app = typer.Typer(no_args_is_help=True)


def _llm(work_dir: Path, deadline: float | None = None):
    if os.environ.get("VDG_FIXTURE_LLM") == "1":
        return FixtureLlm()
    return CodexWorkflowLlm(CodexCliAdapter(work_dir=work_dir, deadline=deadline))


@app.command("compile")
def compile_command(
    brand: str = typer.Option(..., "--brand"),
    post_file: Path = typer.Option(..., "--post-file", exists=True, readable=True),
    output: Path = typer.Option(..., "--output"),
    profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root"),
    project: str | None = typer.Option(None, "--project"),
    runs_root: Path = typer.Option(Path("runs"), "--runs-root"),
) -> None:
    """Compile a validated Decision Card from a publication-ready post."""
    try:
        profile = load_profile(profiles_root, brand)
        llm = _llm(output.parent / ".codex-tmp")
        raw_post = post_file.read_text(encoding="utf-8")
        result = compile_post(profile, raw_post, llm, runs_root, project_override=project)
        write_card(output, result.card)
        typer.echo(f"DECISION_CARD_READY: {output} (run: {result.trace_path.parent})")
    except (ProfileError, CompilationError) as error:
        raise typer.BadParameter(str(error)) from error
    except CodexCliError as error:
        raise typer.BadParameter(f"PROVIDER_UNAVAILABLE: {error}") from error


@app.command("validate-profile")
def validate_profile(brand: str = typer.Option(..., "--brand"), profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root")) -> None:
    profile = load_profile(profiles_root, brand)
    typer.echo(f"PROFILE_VALID: {profile.global_brand_id}")


@app.command("mysql-worker")
def mysql_worker(
    profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root"),
    runs_root: Path = typer.Option(Path("runs"), "--runs-root"),
    env_file: Path = typer.Option(Path(".env"), "--env-file"),
    batch_size: int = typer.Option(10, "--batch-size", min=1, max=100),
    poll_seconds: int = typer.Option(15, "--poll-seconds", min=1, max=3600),
    once: bool = typer.Option(False, "--once"),
) -> None:
    """Claim PENDING TwitterStudio jobs and write only external prompt fields."""
    try:
        repository = MySqlPromptRepository.connect(MySqlConfig.from_environment(env_file))
    except MySqlAdapterError as error:
        raise typer.BadParameter(str(error)) from error

    def compile_job(job: ExternalPromptJob) -> str:
        deadline = time.monotonic() + PROCESSING_TIMEOUT_SECONDS
        profile = load_profile(profiles_root, job.globalbd_id)
        result = compile_post(
            profile,
            job.final_text,
            _llm(runs_root / ".codex-tmp", deadline=deadline),
            runs_root,
            integration_mode=job.visual_integration_mode,
            visual_project_id=job.visual_project_id,
        )
        if time.monotonic() > deadline:
            raise CompilationError("generation deadline exceeded")
        return extract_render_prompt(result.card)

    try:
        stale = repository.fail_stale()
        if stale:
            typer.echo(f"MYSQL_FAILED_STALE: {stale}")
        poller = ExternalPromptPoller(repository, compile_job, retries=3)
        while True:
            result = poller.run_once(batch_size)
            if result.claimed:
                typer.echo(f"MYSQL_BATCH: claimed={result.claimed} ready={result.ready} errors={result.errors}")
            if once:
                return
            time.sleep(poll_seconds)
    finally:
        repository.close()


@app.command("manual-prompt-worker")
def manual_prompt_worker(
    profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root"),
    runs_root: Path = typer.Option(Path("runs"), "--runs-root"),
    env_file: Path = typer.Option(Path(".env"), "--env-file"),
    batch_size: int = typer.Option(10, "--batch-size", min=1, max=100),
    poll_seconds: int = typer.Option(15, "--poll-seconds", min=1, max=3600),
    once: bool = typer.Option(False, "--once"),
) -> None:
    """Claim only manual Telegram visual-prompt jobs and write renderer prompts."""
    try:
        repository = ManualVisualPromptRepository.connect(MySqlConfig.from_environment(env_file))
    except MySqlAdapterError as error:
        raise typer.BadParameter(str(error)) from error

    def compile_job(job: ManualVisualPromptJob) -> str:
        deadline = time.monotonic() + PROCESSING_TIMEOUT_SECONDS
        profile = load_profile(profiles_root, job.globalbd_id)
        result = compile_post(
            profile,
            job.post_text,
            _llm(runs_root / ".codex-tmp", deadline=deadline),
            runs_root,
            integration_mode=None if job.visual_integration_mode == "ORGANIC" else job.visual_integration_mode,
            visual_project_id=None if job.visual_integration_mode == "ORGANIC" else job.visual_project_id,
        )
        if time.monotonic() > deadline:
            raise CompilationError("generation deadline exceeded")
        return extract_render_prompt(result.card)

    try:
        stale = repository.fail_stale()
        if stale:
            typer.echo(f"MANUAL_PROMPT_FAILED_STALE: {stale}")
        poller = ManualVisualPromptPoller(repository, compile_job, retries=3)
        while True:
            result = poller.run_once(batch_size)
            if result.claimed:
                typer.echo(f"MANUAL_PROMPT_BATCH: claimed={result.claimed} ready={result.ready} errors={result.errors}")
            if once:
                return
            time.sleep(poll_seconds)
    finally:
        repository.close()


@app.command("compile-edit")
def compile_edit_command(
    source_image: Path = typer.Option(..., "--source-image"),
    change: list[str] = typer.Option(..., "--change"),
    preserve: list[str] = typer.Option([], "--preserve"),
    forbidden: list[str] = typer.Option([], "--forbidden"),
    output: Path = typer.Option(..., "--output"),
) -> None:
    """Prepare a local IMAGE_EDIT packet without recompiling the concept."""
    try:
        packet = compile_edit_packet(str(source_image), change, preserve, forbidden)
    except EditConstraintError as error:
        raise typer.BadParameter(str(error)) from error
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(packet, indent=2), encoding="utf-8")
    typer.echo(f"IMAGE_EDIT_PACKET_READY: {output}")


@app.command("record-feedback")
def record_feedback(
    run: str = typer.Option(..., "--run"),
    verdict: str = typer.Option(..., "--verdict"),
    note: str = typer.Option("", "--note"),
    image_path: Path | None = typer.Option(None, "--image-path"),
    feedback_root: Path = typer.Option(Path("feedback"), "--feedback-root"),
    series_state: Path | None = typer.Option(None, "--series-state"),
) -> None:
    """Store manual image acceptance or rejection as calibration data only."""
    if verdict not in {"IMAGE_ACCEPTED", "IMAGE_REJECTED"}:
        raise typer.BadParameter("verdict must be IMAGE_ACCEPTED or IMAGE_REJECTED")
    feedback_root.mkdir(parents=True, exist_ok=True)
    record = {"run_id": run, "verdict": verdict, "note": note, "image_path": str(image_path) if image_path else None, "recorded_at": datetime.now(UTC).isoformat()}
    path = feedback_root / f"{run}.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    if verdict == "IMAGE_ACCEPTED" and series_state is not None:
        trace_path = Path(run) / "trace.json"
        if not trace_path.exists():
            raise typer.BadParameter("series-state update requires --run to be a run directory containing trace.json")
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
        route = trace.get("route", {})
        if route.get("integration_mode") != "SPONSORED_SERIES" or not route.get("project_id"):
            raise typer.BadParameter("series-state can only be updated from a SPONSORED_SERIES run")
        winner = trace.get("winner", {})
        state = load_series_state(series_state, route["project_id"], "approved recurring bridge")
        state = update_series_state(state, {"micro_story_type": str(winner.get("central_metaphor", "approved concept")), "composition_signature": str(winner.get("focal_point", "approved focal point")), "primary_action": str(winner.get("primary_action", "approved action"))})
        write_series_state(series_state, state)
    typer.echo(f"FEEDBACK_RECORDED: {path}")


if __name__ == "__main__":
    app()
