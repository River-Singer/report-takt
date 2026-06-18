from __future__ import annotations

from typing import Any


def validate_rendered_chrome(
    layout_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    required = {
        "chrome-footer-divider",
        "chrome-classification",
        "chrome-confidentiality",
        "chrome-page-number",
        "chrome-brand",
        "title-eyebrow",
        "title-main",
        "title-note",
        "title-divider",
    }
    footer = brand_chrome_ir["footer"]
    header = brand_chrome_ir["header"]
    expected_geometry = {
        "chrome-footer-divider": (32, footer["divider_y_px"], 1216, 0),
        "chrome-classification": (
            footer["classification"]["x"], footer["classification"]["y"],
            footer["classification"]["w"], footer["classification"]["h"],
        ),
        "chrome-confidentiality": (
            footer["confidentiality"]["x"], footer["confidentiality"]["y"],
            footer["confidentiality"]["w"], footer["confidentiality"]["h"],
        ),
        "chrome-page-number": (
            footer["page_number"]["x"], footer["page_number"]["y"],
            footer["page_number"]["w"], footer["page_number"]["h"],
        ),
        "chrome-brand": (
            footer["company_brand_mark"]["x"], footer["company_brand_mark"]["y"],
            footer["company_brand_mark"]["w"], footer["company_brand_mark"]["h"],
        ),
        "title-eyebrow": (
            header["eyebrow"]["x"], header["eyebrow"]["y"],
            header["eyebrow"]["w"], header["eyebrow"]["h"],
        ),
        "title-main": (
            header["title_x_px"], header["title_y_px"], header["title_w_px"], 44,
        ),
        "title-note": (
            header["note"]["x"], header["note"]["y"],
            header["note"]["w"], header["note"]["h"],
        ),
        "title-divider": (
            header["title_x_px"], header["divider"]["y_px"], header["title_w_px"], 0,
        ),
    }
    company = company_ir["company"]
    for slide in layout_ir.get("slides", []):
        by_id = {item["element_id"]: item for item in slide.get("elements", [])}
        missing = sorted(required - set(by_id))
        if missing:
            issues.append({
                "severity": "error",
                "code": "MISSING_STANDARD_CHROME",
                "slide_id": slide["slide_id"],
                "elements": missing,
            })
        for element_id, expected in expected_geometry.items():
            element = by_id.get(element_id)
            if not element:
                continue
            actual = (element["x"], element["y"], element["w"], element["h"])
            if actual != expected:
                issues.append({
                    "severity": "error",
                    "code": "CHROME_GEOMETRY_MISMATCH",
                    "slide_id": slide["slide_id"],
                    "element_id": element_id,
                    "expected": expected,
                    "actual": actual,
                })
        brand = by_id.get("chrome-brand", {}).get("text", "")
        if company["company_cn"] not in brand or company["company_en"] not in brand:
            issues.append({
                "severity": "error",
                "code": "COMPANY_BRAND_MISMATCH",
                "slide_id": slide["slide_id"],
            })
        expected_text = {
            "chrome-classification": company["classification_label"],
            "chrome-confidentiality": company["confidentiality_text"],
            "chrome-page-number": str(slide.get("page_number", "")),
        }
        for element_id, expected in expected_text.items():
            if by_id.get(element_id, {}).get("text") != expected:
                issues.append({
                    "severity": "error",
                    "code": "CHROME_TEXT_MISMATCH",
                    "slide_id": slide["slide_id"],
                    "element_id": element_id,
                    "expected": expected,
                    "actual": by_id.get(element_id, {}).get("text"),
                })
        if not by_id.get("title-main", {}).get("text"):
            issues.append({
                "severity": "error",
                "code": "EMPTY_STANDARD_HEADER_TITLE",
                "slide_id": slide["slide_id"],
            })
    return issues
