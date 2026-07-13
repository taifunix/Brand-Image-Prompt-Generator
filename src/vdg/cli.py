from __future__ import annotations

import os
import json
from datetime import UTC, datetime
from pathlib import Path

import typer

from vdg.adapters.codex_cli import CodexCliAdapter
from vdg.adapters.llm import CodexWorkflowLlm, FixtureLlm
from vdg.core.card_qa import validate_card
from vdg.core.policy import select_winner
from vdg.handoff.card import compile_card, write_card
from vdg.profiles.loader import ProfileError, load_profile

app = typer.Typer(no_args_is_help=True)


def _llm(work_dir: Path):
    if os.environ.get("VDG_FIXTURE_LLM") == "1":
        return FixtureLlm()
    return CodexWorkflowLlm(CodexCliAdapter(work_dir=work_dir))


@app.command("compile")
def compile_command(
    brand: str = typer.Option(..., "--brand"),
    post_file: Path = typer.Option(..., "--post-file", exists=True, readable=True),
    output: Path = typer.Option(..., "--output"),
    profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root"),
    project: str | None = typer.Option(None, "--project"),
) -> None:
    """Compile a validated Decision Card from a publication-ready post."""
    try:
        profile = load_profile(profiles_root, brand)
        llm = _llm(output.parent / ".codex-tmp")
        analysis = llm.analyze(post_file.read_text(encoding="utf-8"))
        candidates = llm.candidates(analysis)
        if len(candidates) != 3:
            raise typer.BadParameter("LLM must return exactly three candidates")
        winner = select_winner(candidates)
        if winner is None:
            raise typer.BadParameter("NO_VALID_CONCEPT: no candidate passed gates and score thresholds")
        card = compile_card(profile, winner)
        review = llm.review_card(card, winner)
        deterministic_qa = validate_card(card, post_file.read_text(encoding="utf-8"))
        if review.get("status") != "PASS" or not deterministic_qa.passed:
            raise typer.BadParameter(f"CARD_REPAIR_REQUIRED: {review.get('issues', [])}")
        write_card(output, card)
        typer.echo(f"DECISION_CARD_READY: {output}")
    except ProfileError as error:
        raise typer.BadParameter(str(error)) from error


@app.command("validate-profile")
def validate_profile(brand: str = typer.Option(..., "--brand"), profiles_root: Path = typer.Option(Path("profiles"), "--profiles-root")) -> None:
    profile = load_profile(profiles_root, brand)
    typer.echo(f"PROFILE_VALID: {profile.global_brand_id}")


@app.command("record-feedback")
def record_feedback(
    run: str = typer.Option(..., "--run"),
    verdict: str = typer.Option(..., "--verdict"),
    note: str = typer.Option("", "--note"),
    image_path: Path | None = typer.Option(None, "--image-path"),
    feedback_root: Path = typer.Option(Path("feedback"), "--feedback-root"),
) -> None:
    """Store manual image acceptance or rejection as calibration data only."""
    if verdict not in {"IMAGE_ACCEPTED", "IMAGE_REJECTED"}:
        raise typer.BadParameter("verdict must be IMAGE_ACCEPTED or IMAGE_REJECTED")
    feedback_root.mkdir(parents=True, exist_ok=True)
    record = {"run_id": run, "verdict": verdict, "note": note, "image_path": str(image_path) if image_path else None, "recorded_at": datetime.now(UTC).isoformat()}
    path = feedback_root / f"{run}.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    typer.echo(f"FEEDBACK_RECORDED: {path}")


if __name__ == "__main__":
    app()
