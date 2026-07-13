from __future__ import annotations

from pathlib import Path

from vdg.core.card_qa import validate_card
from vdg.handoff.card import compile_card, extract_render_prompt
from vdg.profiles.loader import BrandProfile


def test_card_qa_rejects_card_with_raw_post_or_four_uploads():
    card = "# Decision Card\n" + "The original post text\n" + "\n".join(f"- file-{n}.png" for n in range(4))
    result = validate_card(card, "The original post text")
    assert not result.passed
    assert "raw_post_leakage" in result.issues
    assert "too_many_references" in result.issues


def test_card_qa_accepts_preloaded_project_source_section():
    card = """# Decision Card
## Target ChatGPT Project
Navigator
## Active Project Sources (already uploaded)
- character.png
## Prompt
No dashboard or unapproved assets. Framing lock — WHOLE_FIGURE_SAFE: use clear safe margins.
## Acceptance checklist
- One focal point.
## Do not change
Do not add claims.
"""
    assert validate_card(card, "Original post").passed


def test_prompt_names_active_reference_file() -> None:
    profile = BrandProfile("NAV", "Navigator", "Navigator Visuals", Path("."), {"project_sources_preloaded": True})
    card = compile_card(profile, {
        "visual_thesis": "The viewer should instantly understand that a workflow is simple.",
        "primary_action": "placing a card on a route",
        "central_metaphor": "a clear route",
        "focal_point": "the card",
        "support_cluster": "one route",
        "helper": "AI_SPARK",
        "text_plan": {"labels": []},
    }, {"assets": [
        {"source_path": "C:/refs/01_NAVIGATOR_CHARACTER_SHEET.png", "role": ["character_identity"]},
        {"source_path": "C:/refs/AI_SPARK_REFERENCE.png", "role": ["helper_identity"], "prompt_reference": "AI_SPARK helper identity"},
    ]})
    assert "`AI_SPARK_REFERENCE.png` (AI_SPARK helper identity)" in card
    assert "Framing lock — WHOLE_FIGURE_SAFE" in card
    prompt = extract_render_prompt(card)
    assert prompt.startswith("Use these already uploaded Project Source files")
    assert "`" not in prompt


def test_card_qa_requires_a_framing_lock() -> None:
    card = """# Decision Card
## Target ChatGPT Project
Navigator
## Active Project Sources (already uploaded)
- character.png
## Prompt
No dashboard or unapproved assets.
## Acceptance checklist
- One focal point.
## Do not change
Do not add claims.
"""
    result = validate_card(card, "Original post")
    assert not result.passed
    assert "missing_framing_lock" in result.issues
