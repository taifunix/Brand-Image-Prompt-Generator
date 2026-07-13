from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


class SchemaValidationError(ValueError):
    """Raised when an artifact does not conform to its declared schema."""


def validate_json_schema(schema_path: Path | dict[str, Any], payload: dict[str, Any]) -> None:
    """Validate a JSON payload and report the first failing field path."""
    schema = schema_path if isinstance(schema_path, dict) else json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda error: list(error.path))
    if not errors:
        return
    error = errors[0]
    path = ".".join(str(part) for part in error.path) or "$"
    raise SchemaValidationError(f"Schema validation failed at {path}: {error.message}")
