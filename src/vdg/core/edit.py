from __future__ import annotations

from typing import Any


class EditConstraintError(ValueError):
    pass


def compile_edit_packet(source_image: str, requested_changes: list[str], preserve_constraints: list[str], forbidden_changes: list[str] | None = None) -> dict[str, Any]:
    frozen = {item.lower() for item in preserve_constraints}
    for change in requested_changes:
        if any(token in change.lower() for token in frozen):
            raise EditConstraintError(f"Requested change touches a frozen domain: {change}")
    forbidden = sorted(frozen | {item.lower() for item in (forbidden_changes or [])})
    return {"task": "IMAGE_EDIT", "source_image": source_image, "preserve": preserve_constraints, "change": requested_changes, "forbidden": forbidden}
