from __future__ import annotations

from typing import Any


FAILURE_CLASS = {
    "F01_IDENTITY_DRIFT": "REPAIR_RENDER", "F02_MULTIPLE_FOCAL_POINTS": "REBUILD_CONCEPT",
    "F03_PASSIVE_NAVIGATOR": "REPAIR_RENDER", "F04_TEXT_OVERLOAD": "REPAIR_RENDER",
    "F05_PROJECT_DOMINANCE": "REPAIR_RENDER", "F06_UNCLEAR_VISUAL_THESIS": "REBUILD_CONCEPT",
    "F07_ACCIDENTAL_CROP": "REPAIR_RENDER", "F08_BACKGROUND_COMPETITION": "REPAIR_RENDER",
    "F09_UNAPPROVED_ASSET": "REPAIR_RENDER", "F10_INVENTED_CLAIM": "REBUILD_CONCEPT",
    "F11_EXCESSIVE_DETAIL": "REPAIR_RENDER", "F12_SERIES_REPETITION": "REBUILD_CONCEPT",
    "F13_SCENE_DRIFT": "REBUILD_CONCEPT", "F14_LINE_BY_LINE_TRANSLATION": "REBUILD_CONCEPT",
    "F15_PASSIVE_PRESENTER": "REBUILD_CONCEPT", "F16_CHARACTER_UI_DISCONNECTION": "REPAIR_RENDER",
    "F17_DECORATIVE_HELPER": "REPAIR_RENDER", "F18_INFORMATION_STACKING": "REBUILD_CONCEPT",
}


def build_qa_report(failure_codes: list[str], notes: list[str] | None = None) -> dict[str, Any]:
    unknown = set(failure_codes) - FAILURE_CLASS.keys()
    if unknown:
        raise ValueError(f"Unknown QA failure codes: {sorted(unknown)}")
    if not failure_codes:
        status = "PASS"
    elif any(FAILURE_CLASS[code] == "REBUILD_CONCEPT" for code in failure_codes):
        status = "REBUILD_CONCEPT"
    elif len(failure_codes) == 1 and failure_codes[0] == "F07_ACCIDENTAL_CROP":
        status = "LOCAL_EDIT"
    else:
        status = "REPAIR_RENDER"
    return {"version": "1.0.0", "status": status, "failure_codes": failure_codes, "passed_checks": [] if failure_codes else ["ALL_CHECKS"], "failed_checks": failure_codes, "notes": notes or []}


def build_repair_packet(report: dict[str, Any], frozen_decision: dict[str, Any]) -> dict[str, Any] | None:
    repair_class = report["status"]
    if repair_class == "PASS":
        return None
    preserve = [str(frozen_decision.get("visual_thesis", "")), str(frozen_decision.get("central_metaphor", ""))]
    preserve = [item for item in preserve if item]
    if repair_class == "REBUILD_CONCEPT":
        return {"version": "1.0.0", "repair_class": repair_class, "failure_codes": report["failure_codes"], "preserve": preserve, "change": ["Return to Concept Director and create new candidate structure."], "forbidden": ["Do not silently change the frozen decision inside Render Compiler."]}
    changes = ["Correct only the reported rendering defect."]
    if "F07_ACCIDENTAL_CROP" in report["failure_codes"]:
        changes.append("Restore the frozen framing mode: either a complete Navigator with safe margins or a clean waist-up crop; never clip a side, joint, hand, leg, or foot.")
    return {"version": "1.0.0", "repair_class": repair_class, "failure_codes": report["failure_codes"], "preserve": preserve, "change": changes, "forbidden": ["Do not change visual thesis.", "Do not change central metaphor.", "Do not change scene module."]}
