from __future__ import annotations

from pathlib import Path
from typing import Any

from vdg.profiles.loader import BrandProfile


def compile_card(profile: BrandProfile, decision: dict[str, Any]) -> str:
    assets = profile.config.get("canonical_assets", [])[:3]
    uploads = "\n".join(f"- `{asset['path']}` — {asset.get('role', 'reference')}" for asset in assets) or "- No additional upload required."
    return f"""# Decision Card
## Target ChatGPT Project
{profile.chatgpt_project_name}

## Upload exactly these files
{uploads}

## Prompt
Create one 4:5 communication illustration. {decision['visual_thesis']} Show the canonical brand guide actively: {decision['primary_action']}. Central metaphor: {decision['central_metaphor']}. Keep one focal point ({decision['focal_point']}), one support cluster ({decision['support_cluster']}), a simple LEVEL_0 neutral background, no body text, no dashboard, no cinematic interior, and no unapproved claims or assets.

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
