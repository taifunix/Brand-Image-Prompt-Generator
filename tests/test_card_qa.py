from __future__ import annotations

from vdg.core.card_qa import validate_card


def test_card_qa_rejects_card_with_raw_post_or_four_uploads():
    card = "# Decision Card\n" + "The original post text\n" + "\n".join(f"- file-{n}.png" for n in range(4))
    result = validate_card(card, "The original post text")
    assert not result.passed
    assert "raw_post_leakage" in result.issues
    assert "too_many_references" in result.issues
