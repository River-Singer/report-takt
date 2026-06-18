from __future__ import annotations

import json
from pathlib import Path
from typing import Any


SCHEMA_DIR = Path(__file__).resolve().parent / "schemas"


class ValidationError(Exception):
    """Raised when an IR document does not satisfy the minimal schema."""


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_required(document: dict[str, Any], schema: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    for key in schema.get("required", []):
        if key not in document:
            issues.append({"severity": "error", "code": "MISSING_REQUIRED", "field": key})

    properties = schema.get("properties", {})
    for key, rules in properties.items():
        if key not in document:
            continue
        expected = rules.get("type")
        if expected == "object" and not isinstance(document[key], dict):
            issues.append({"severity": "error", "code": "TYPE_MISMATCH", "field": key, "expected": expected})
        if expected == "array" and not isinstance(document[key], list):
            issues.append({"severity": "error", "code": "TYPE_MISMATCH", "field": key, "expected": expected})
        if expected == "string" and not isinstance(document[key], str):
            issues.append({"severity": "error", "code": "TYPE_MISMATCH", "field": key, "expected": expected})
        if expected == "boolean" and not isinstance(document[key], bool):
            issues.append({"severity": "error", "code": "TYPE_MISMATCH", "field": key, "expected": expected})

        enum_values = rules.get("enum")
        if enum_values and document[key] not in enum_values:
            issues.append({"severity": "error", "code": "ENUM_MISMATCH", "field": key, "allowed": enum_values})
    return issues


def validate_ir(schema_name: str, document: dict[str, Any]) -> dict[str, Any]:
    schema_path = SCHEMA_DIR / f"{schema_name}.schema.json"
    if not schema_path.exists():
        raise ValidationError(f"Schema not found: {schema_name}")
    schema = load_json(schema_path)

    try:
        import jsonschema  # type: ignore

        jsonschema.validate(instance=document, schema=schema)
        issues: list[dict[str, Any]] = []
    except ImportError:
        issues = validate_required(document, schema)
    except Exception as exc:
        issues = [{"severity": "error", "code": "JSONSCHEMA_ERROR", "message": str(exc)}]

    return {
        "schema_version": "1.0.0",
        "schema_name": schema_name,
        "passed": not any(i["severity"] == "error" for i in issues),
        "issues": issues,
    }


def assert_valid(schema_name: str, document: dict[str, Any]) -> None:
    report = validate_ir(schema_name, document)
    if not report["passed"]:
        raise ValidationError(f"{schema_name} failed validation: {report['issues']}")
