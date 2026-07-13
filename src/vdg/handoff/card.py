from __future__ import annotations

from pathlib import Path
from typing import Any

from vdg.profiles.loader import BrandProfile


def compile_card(profile: BrandProfile, decision: dict[str, Any], asset_manifest: dict[str, Any] | None = None, project_name: str | None = None) -> str:
    """Render final frozen decisions as an English manual ChatGPT handoff."""
    assets = (asset_manifest or {}).get("assets", []) or profile.config.get("canonical_assets", [])[:3]
    sources_preloaded = bool(profile.config.get("project_sources_preloaded", False))
    source_heading = "## Active Project Sources (already uploaded)" if sources_preloaded else "## Upload exactly these files"
    uploads = "\n".join(
        f"- `{asset.get('source_path', asset.get('path'))}` — {', '.join(asset.get('role', ['reference'])) if isinstance(asset.get('role'), list) else asset.get('role', 'reference')}"
        for asset in assets
    ) or "- No additional upload required."
    active_reference_names = "; ".join(
        f"`{Path(str(asset.get('source_path', asset.get('path')))).name}`"
        + (f" ({asset['prompt_reference']})" if asset.get("prompt_reference") else "")
        for asset in assets
    )
    source_instruction = (
        f"Use these already uploaded Project Source files as the active visual references: {active_reference_names}."
        if sources_preloaded
        else f"Use these uploaded files as the active visual references: {active_reference_names}."
    )
    project_line = f" Use the approved {project_name} project identity only where listed in the uploads." if project_name else ""
    labels = decision.get("text_plan", {}).get("labels", [])
    text_line = f" Use only these short labels if rendered: {', '.join(labels)}; no other text." if labels else " Do not render text."
    helper = decision.get("helper")
    helper_line = f" Include {helper} only as a subordinate functional helper that supports the focal action; do not add any other character." if helper else " Do not add a helper or extra character."
    framing_mode = decision.get("framing_mode", "WHOLE_FIGURE_SAFE")
    framing_line = (
        " Framing lock — WHOLE_FIGURE_SAFE: keep Navigator's entire chosen pose inside the canvas with clear neutral safe margins on every side. She may stand, sit, crouch, lean, walk, or use another natural pose. Natural occlusion by her own pose or the primary object is allowed; no body part may be cut by a canvas edge or pressed against it."
        if framing_mode == "WHOLE_FIGURE_SAFE"
        else " Framing lock — WAIST_UP_SAFE: use a clean deliberate waist-up crop only; keep Navigator's head, hair, full side silhouette, arms and hands fully inside the canvas with clear safe margins. Do not show or clip partial legs, feet, hands, or any side of her body."
    )
    thesis = str(decision["visual_thesis"]).rstrip(".")
    action = str(decision["primary_action"]).rstrip(".")
    metaphor = str(decision["central_metaphor"]).rstrip(".")
    focal_point = str(decision["focal_point"]).rstrip(".")
    support_cluster = str(decision["support_cluster"]).rstrip(".")
    return f"""# Decision Card
## Target ChatGPT Project
{profile.chatgpt_project_name}

{source_heading}
{uploads}

## Prompt
{source_instruction} Create one {decision.get('aspect_ratio', '4:5')} communication illustration. {thesis}. Show {profile.display_name} actively: {action}. Central metaphor: {metaphor}. Keep one focal point ({focal_point}), one support cluster ({support_cluster}), a simple {decision.get('background_level', 'LEVEL_0')} neutral background, no body text, no dashboard, no cinematic interior, and no unapproved claims or assets.{framing_line}{text_line}{helper_line}{project_line}

## Acceptance checklist
- One visual thesis and one mobile-readable focal point.
- Graphics carry the meaning; text is not a poster.
- Preserve the approved brand identity and functional helper role.
- Follow the frozen framing lock; accidental crop or border contact is a failure.

## Do not change
Do not reinterpret the thesis, change the scene module, add claims, add extra characters, or use unlisted assets.
"""


def write_card(path: Path, card: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(card, encoding="utf-8")


def extract_render_prompt(card: str) -> str:
    """Return the plain-text renderer payload from a validated Decision Card."""
    try:
        prompt = card.split("## Prompt\n", 1)[1].split("\n\n## Acceptance checklist", 1)[0].strip()
        return prompt.replace("`", "")
    except IndexError as error:
        raise ValueError("Decision Card has no extractable Prompt section") from error
