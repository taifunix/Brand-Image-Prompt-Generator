from __future__ import annotations

from vdg.core.quality import build_qa_report, build_repair_packet


def test_qa_selects_rebuild_for_concept_failure() -> None:
    report = build_qa_report(["F02_MULTIPLE_FOCAL_POINTS"])
    assert report["status"] == "REBUILD_CONCEPT"
    packet = build_repair_packet(report, {"visual_thesis": "fixed thesis", "central_metaphor": "route"})
    assert "fixed thesis" in packet["preserve"]


def test_qa_selects_repair_render_for_identity_failure() -> None:
    report = build_qa_report(["F01_IDENTITY_DRIFT"])
    assert report["status"] == "REPAIR_RENDER"
    packet = build_repair_packet(report, {"visual_thesis": "fixed thesis", "central_metaphor": "route"})
    assert "central metaphor" in " ".join(packet["forbidden"]).lower()
