from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CardQaResult:
    passed: bool
    issues: tuple[str, ...]


def validate_card(card: str, post_text: str) -> CardQaResult:
    """Deterministic preflight checks before a Card becomes operator-visible."""
    issues: list[str] = []
    required_sections = ("# Decision Card", "## Target ChatGPT Project", "## Upload exactly these files", "## Prompt", "## Acceptance checklist", "## Do not change")
    if any(section not in card for section in required_sections):
        issues.append("missing_required_section")
    if post_text.strip() and post_text.strip() in card:
        issues.append("raw_post_leakage")
    uploads = card.split("## Upload exactly these files", 1)[1].split("## Prompt", 1)[0] if "## Prompt" in card and "## Upload exactly these files" in card else card
    if len([line for line in uploads.splitlines() if line.lstrip().startswith("-")]) > 3:
        issues.append("too_many_references")
    if "dashboard" not in card.lower() or "unapproved" not in card.lower():
        issues.append("missing_avoid_rules")
    return CardQaResult(not issues, tuple(issues))
