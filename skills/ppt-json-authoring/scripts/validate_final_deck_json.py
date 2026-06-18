from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("JSON root must be an object")
    return data


def issue(code: str, message: str, path: str) -> dict[str, str]:
    return {"severity": "error", "code": code, "message": message, "path": path}


def validate(deck: dict[str, Any]) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    for key in ["schema_version", "deck_id", "title", "company", "output_profile", "slides"]:
        if key not in deck:
            issues.append(issue("MISSING_REQUIRED", f"Missing required field: {key}", key))

    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        issues.append(issue("INVALID_SLIDES", "slides must be a non-empty array", "slides"))
        return issues

    seen_slide_ids: set[str] = set()
    for idx, slide in enumerate(slides):
        path = f"slides[{idx}]"
        if not isinstance(slide, dict):
            issues.append(issue("TYPE_MISMATCH", "slide must be an object", path))
            continue
        for key in ["slide_id", "page_role", "title", "message", "components"]:
            if key not in slide:
                issues.append(issue("MISSING_REQUIRED", f"Missing slide field: {key}", f"{path}.{key}"))
        slide_id = slide.get("slide_id")
        if isinstance(slide_id, str):
            if slide_id in seen_slide_ids:
                issues.append(issue("DUPLICATE_SLIDE_ID", f"Duplicate slide_id: {slide_id}", f"{path}.slide_id"))
            seen_slide_ids.add(slide_id)
        components = slide.get("components")
        if not isinstance(components, list) or not components:
            issues.append(issue("INVALID_COMPONENTS", "components must be a non-empty array", f"{path}.components"))
            continue
        for cidx, component in enumerate(components):
            cpath = f"{path}.components[{cidx}]"
            if not isinstance(component, dict):
                issues.append(issue("TYPE_MISMATCH", "component must be an object", cpath))
                continue
            for key in ["component_id", "component_type"]:
                if key not in component:
                    issues.append(issue("MISSING_REQUIRED", f"Missing component field: {key}", f"{cpath}.{key}"))
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate minimal final_deck_json contract.")
    parser.add_argument("json_path", type=Path)
    args = parser.parse_args()

    try:
        deck = load_json(args.json_path)
        issues = validate(deck)
    except Exception as exc:
        issues = [issue("LOAD_ERROR", str(exc), str(args.json_path))]

    report = {
        "schema_version": "1.0.0",
        "schema_name": "final_deck_json",
        "passed": not issues,
        "issues": issues,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
