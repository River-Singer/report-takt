#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ALLOWED_LAYOUTS = {
    "E01-COVER",
    "E02-AGENDA",
    "E03-EXEC-SUMMARY",
    "E04-CONTEXT-FACTS",
    "E05-FIVE-CARDS",
    "E06-METHOD-PATH",
    "E07-DECISION-MATRIX",
    "E08-BUDGET-BAR",
    "E09-DONUT-KPI",
    "E10-TIMELINE",
    "E11-ORG-GOVERNANCE",
    "E12-PROCESS",
    "E13-ARCHITECTURE",
    "E14-RISK-CONTROL",
    "E15-IMAGE-EVIDENCE",
    "E16-APPENDIX-TABLE",
}


def _attrs(tag: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, value in re.findall(r'([\w:-]+)\s*=\s*"([^"]*)"', tag):
        result[key] = value
    return result


def _production_slides(html: str) -> list[dict[str, str]]:
    slides: list[dict[str, str]] = []
    for match in re.finditer(r"<main\b([^>]*)>", html, flags=re.IGNORECASE):
        attrs = _attrs(match.group(0))
        classes = attrs.get("class", "")
        class_names = set(classes.split())
        if ("slide" in class_names or "enterprise-slide" in class_names) and attrs.get("data-slide-id"):
            slides.append(attrs)
    return slides


def validate(path: Path) -> tuple[bool, list[dict[str, str]]]:
    html = path.read_text(encoding="utf-8-sig")
    issues: list[dict[str, str]] = []
    slides = _production_slides(html)

    if slides:
        for slide in slides:
            layout_id = slide.get("data-layout", "")
            if not layout_id:
                issues.append({"severity": "error", "code": "MISSING_DATA_LAYOUT", "slide_id": slide.get("data-slide-id", "")})
            elif layout_id not in ALLOWED_LAYOUTS:
                issues.append({"severity": "error", "code": "UNREGISTERED_LAYOUT", "layout_id": layout_id})
    else:
        issues.append({"severity": "warning", "code": "NO_PRODUCTION_SLIDES", "message": "No data-slide-id slides found; validating as template document."})

    if "SAIC VOLKSWAGEN" not in html:
        issues.append({"severity": "error", "code": "MISSING_COMPANY_BRAND"})
    if "C2-Confidential" not in html:
        issues.append({"severity": "error", "code": "MISSING_CONFIDENTIALITY"})

    if "chrome-brand" in html and not re.search(r'data-id="chrome-brand"[^>]*color:\s*#777777', html, flags=re.IGNORECASE):
        issues.append({"severity": "error", "code": "WRONG_LOGO_COLOR", "expected": "#777777"})

    if slides and "chart-grid-" in html and not re.search(r"chart-grid-[^>]*border-top:\s*1px\s+dashed\s+#e2e8f0", html, flags=re.IGNORECASE):
        issues.append({"severity": "error", "code": "CHART_GRID_NOT_DASHED"})

    for match in re.finditer(r"<img\b([^>]*)>", html, flags=re.IGNORECASE):
        attrs = _attrs(match.group(0))
        if not attrs.get("data-image-slot"):
            issues.append({"severity": "error", "code": "IMAGE_WITHOUT_SLOT", "src": attrs.get("src", "")})

    for slide_body in re.findall(r'<main\b[^>]*data-slide-id="[^"]+"[^>]*>(.*?)</main>', html, flags=re.IGNORECASE | re.DOTALL):
        if re.search(r"<svg\b.*?<text\b", slide_body, flags=re.IGNORECASE | re.DOTALL):
            issues.append({"severity": "error", "code": "SVG_TEXT_IN_PRODUCTION_SLIDE"})

    passed = not any(issue["severity"] == "error" for issue in issues)
    return passed, issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate enterprise baseline HTML output.")
    parser.add_argument("html_path", type=Path)
    args = parser.parse_args(argv)

    passed, issues = validate(args.html_path)
    print(json.dumps({"passed": passed, "issues": issues}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
