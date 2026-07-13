from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from vdg.profiles.loader import normalize_project_id


class RequestClass(StrEnum):
    IMAGE_CREATE = "IMAGE_CREATE"
    IMAGE_EDIT = "IMAGE_EDIT"
    PROMPT_ANALYSIS = "PROMPT_ANALYSIS"
    SYSTEM_BUILD = "SYSTEM_BUILD"
    PROJECT_PACK_BUILD = "PROJECT_PACK_BUILD"


@dataclass(frozen=True)
class RequestRoute:
    request_class: RequestClass
    integration_mode: str
    project_id: str | None
    clean_post_text: str


def route_request(post_text: str, source_image_present: bool = False) -> RequestRoute:
    if source_image_present:
        return RequestRoute(RequestClass.IMAGE_EDIT, "NOT_APPLICABLE", None, post_text.strip())
    mode = "ORGANIC"
    if "[SPONSORED_SERIES]" in post_text:
        mode = "SPONSORED_SERIES"
    elif "[SPONSORED]" in post_text:
        mode = "SPONSORED"
    match = re.search(r"(?im)^Project:\s*(.+?)\s*$", post_text)
    project_id = normalize_project_id(match.group(1)) if match else None
    clean = re.sub(r"(?im)^\[SPONSORED(?:_SERIES)?\]\s*$", "", post_text)
    clean = re.sub(r"(?im)^Project:\s*.+?\s*$", "", clean).strip()
    return RequestRoute(RequestClass.IMAGE_CREATE, mode, project_id, clean)
