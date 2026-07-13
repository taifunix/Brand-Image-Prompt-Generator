from __future__ import annotations

import pytest

from vdg.core.edit import EditConstraintError, compile_edit_packet


def test_local_edit_freezes_untouched_domains() -> None:
    packet = compile_edit_packet("source.png", ["remove a small glare"], ["composition", "characters"])
    assert packet["preserve"] == ["composition", "characters"]
    assert "composition" in packet["forbidden"]


def test_local_edit_rejects_conflicting_change() -> None:
    with pytest.raises(EditConstraintError, match="frozen"):
        compile_edit_packet("source.png", ["change composition to close-up"], ["composition"])
