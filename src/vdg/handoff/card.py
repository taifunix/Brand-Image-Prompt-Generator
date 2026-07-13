from __future__ import annotations

from pathlib import Path
from typing import Any

from vdg.profiles.loader import BrandProfile


def compile_card(profile: BrandProfile, decision: dict[str, Any], asset_manifest: dict[str, Any] | None = None, project_name: str | None = None) -> str:
    """Render final frozen decisions as an English manual ChatGPT handoff."""
    assets = (asset_manifest or {}).get("assets", []) or profile.config.get("canonical_assets", [])[:3]
    uploads = "\n".join(
        f"- `{asset.get('source_path', asset.get('path'))}` — {', '.join(asset.get('role', ['reference'])) if isinstance(asset.get('role'), list) else asset.get('role', 'reference')}"
        for asset in assets
    ) or "- No additional upload required."
    project_line = f" Use the approved {project_name} project identity only where listed in the uploads." if project_name else ""
    return f"""# Decision Card
## Target ChatGPT Project
{profile.chatgpt_project_name}

## Upload exactly these files
{uploads}

## Prompt
Create one {decision.get('aspect_ratio', '4:5')} communication illustration. {decision['visual_thesis']} Show the canonical brand guide actively: {decision['primary_action']}. Central metaphor: {decision['central_metaphor']}. Keep one focal point ({decision['focal_point']}), one support cluster ({decision['support_cluster']}), a simple {decision.get('background_level', 'LEVEL_0')} neutral background, no body text, no dashboard, no cinematic interior, and no unapproved claims or assets.{project_line}

## Acceptance checklist
- One visual thesis and one mobile-readable focal point.
- Graphics carry the meaning; text is not a poster.
- Preserve the approved brand identity and functional helper role.

## Do not change
Do not reinterpret the thesis, change the scene module, add claims, add extra characters, or use unlisted assets.
"""


def write_card(path: Path, card: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(card, encoding="utf-8")
