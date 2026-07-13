from __future__ import annotations

import pytest

from vdg.contracts.schema import SchemaValidationError, validate_json_schema


def test_schema_validator_accepts_conforming_payload(tmp_path):
    schema_path = tmp_path / "record.schema.json"
    schema_path.write_text(
        '{"$schema":"https://json-schema.org/draft/2020-12/schema",'
        '"type":"object","required":["version"],'
        '"properties":{"version":{"const":"1.0.0"}}}',
        encoding="utf-8",
    )
    validate_json_schema(schema_path, {"version": "1.0.0"})


def test_schema_validator_reports_exact_invalid_path(tmp_path):
    schema_path = tmp_path / "record.schema.json"
    schema_path.write_text(
        '{"$schema":"https://json-schema.org/draft/2020-12/schema",'
        '"type":"object","required":["version"],'
        '"properties":{"version":{"const":"1.0.0"}}}',
        encoding="utf-8",
    )
    with pytest.raises(SchemaValidationError, match="version"):
        validate_json_schema(schema_path, {"version": "2.0.0"})
