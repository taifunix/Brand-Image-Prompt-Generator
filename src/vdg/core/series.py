from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_series_state(path: Path, project_id: str, recurring_bridge: str) -> dict[str, Any]:
    if not path.exists():
        return {"version": "1.0.0", "project_id": project_id, "recurring_bridge": recurring_bridge, "recent_entries": []}
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("version") != "1.0.0" or state.get("project_id") != project_id:
        raise ValueError("Series state does not match project")
    return state


def update_series_state(state: dict[str, Any], entry: dict[str, str]) -> dict[str, Any]:
    required = {"micro_story_type", "composition_signature", "primary_action"}
    if not required <= entry.keys():
        raise ValueError("Series entry is missing required continuity fields")
    updated = dict(state)
    updated["recent_entries"] = [*state.get("recent_entries", []), {key: entry[key] for key in required}][-10:]
    return updated


def candidate_repeats_series(state: dict[str, Any], candidate: dict[str, Any]) -> bool:
    """Reject only exact continuity collisions; similar ideas remain permissible."""
    action = str(candidate.get("primary_action", ""))
    signature = str(candidate.get("focal_point", ""))
    story = str(candidate.get("central_metaphor", ""))
    for entry in state.get("recent_entries", []):
        if entry.get("primary_action") == action or entry.get("composition_signature") == signature or entry.get("micro_story_type") == story:
            return True
    return False


def write_series_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")
