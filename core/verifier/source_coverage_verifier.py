from __future__ import annotations

from typing import Any


def validate_source_slide_coverage(
    content_ir: dict[str, Any],
    deck_blueprint: dict[str, Any],
) -> dict[str, Any]:
    expected = content_ir.get("structured_slides", [])
    actual = deck_blueprint.get("slides", [])
    issues: list[dict[str, Any]] = []
    if expected:
        expected_ids = [item["slide_id"] for item in expected]
        actual_ids = [item["slide_id"] for item in actual]
        missing = [slide_id for slide_id in expected_ids if slide_id not in actual_ids]
        unexpected = [slide_id for slide_id in actual_ids if slide_id not in expected_ids]
        if len(actual) != len(expected):
            issues.append(
                {
                    "severity": "error",
                    "code": "SOURCE_SLIDE_COUNT_MISMATCH",
                    "expected": len(expected),
                    "actual": len(actual),
                }
            )
        if missing:
            issues.append(
                {
                    "severity": "error",
                    "code": "SOURCE_SLIDES_MISSING",
                    "slide_ids": missing,
                }
            )
        if unexpected:
            issues.append(
                {
                    "severity": "error",
                    "code": "UNEXPECTED_SAMPLE_SLIDES",
                    "slide_ids": unexpected,
                }
            )
    return {
        "schema_version": "1.0.0",
        "passed": not any(item["severity"] == "error" for item in issues),
        "expected_slide_count": len(expected) if expected else None,
        "actual_slide_count": len(actual),
        "issues": issues,
    }
