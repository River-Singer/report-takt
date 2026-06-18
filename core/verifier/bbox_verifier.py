from __future__ import annotations

from typing import Any


def bbox_intersects(a: dict[str, Any], b: dict[str, Any], min_gap: int = 0) -> bool:
    return not (
        a["x"] + a["w"] + min_gap <= b["x"]
        or b["x"] + b["w"] + min_gap <= a["x"]
        or a["y"] + a["h"] + min_gap <= b["y"]
        or b["y"] + b["h"] + min_gap <= a["y"]
    )


def check_overflow(element: dict[str, Any], safe_area: dict[str, int]) -> bool:
    return not (
        element["x"] >= safe_area["x"]
        and element["y"] >= safe_area["y"]
        and element["x"] + element["w"] <= safe_area["x"] + safe_area["w"]
        and element["y"] + element["h"] <= safe_area["y"] + safe_area["h"]
    )


def _union_area(elements: list[dict[str, Any]]) -> int:
    if not elements:
        return 0
    min_x = min(e["x"] for e in elements)
    min_y = min(e["y"] for e in elements)
    max_x = max(e["x"] + e["w"] for e in elements)
    max_y = max(e["y"] + e["h"] for e in elements)
    return max(0, max_x - min_x) * max(0, max_y - min_y)


def verify_layout(layout_ir: dict[str, Any]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    safe = layout_ir["safe_area"]
    min_gap = layout_ir.get("min_gap_px", 8)
    safe_area_size = safe["w"] * safe["h"]
    fill_ratios: list[float] = []

    for slide in layout_ir["slides"]:
        content_elements = [e for e in slide["elements"] if not e.get("is_chrome")]
        overlap_elements = [
            e
            for e in content_elements
            if not e.get("is_decoration") and e["type"] not in {"connector"}
        ]

        for element in content_elements:
            if not element.get("safe_area_exempt") and check_overflow(element, safe):
                issues.append({
                    "severity": "error",
                    "code": "OVERFLOW",
                    "slide_id": slide["slide_id"],
                    "element_id": element["element_id"],
                })
            font_px = element.get("style", {}).get("font_px")
            if font_px is not None and font_px < 12:
                issues.append({
                    "severity": "error",
                    "code": "FONT_TOO_SMALL",
                    "slide_id": slide["slide_id"],
                    "element_id": element["element_id"],
                    "font_px": font_px,
                })

        for idx, a in enumerate(overlap_elements):
            for b in overlap_elements[idx + 1 :]:
                if bbox_intersects(a, b, min_gap=min_gap):
                    issues.append({
                        "severity": "error",
                        "code": "OVERLAP",
                        "slide_id": slide["slide_id"],
                        "a": a["element_id"],
                        "b": b["element_id"],
                    })

        metric_elements = [e for e in content_elements if not e.get("metric_exempt")]
        fill_ratio = _union_area(metric_elements) / safe_area_size
        fill_ratios.append(fill_ratio)
        if fill_ratio < 0.45 or fill_ratio > 0.82:
            issues.append({
                "severity": "warning",
                "code": "FILL_RATIO_OUT_OF_RANGE",
                "slide_id": slide["slide_id"],
                "fill_ratio": round(fill_ratio, 3),
            })

    return {
        "schema_version": "1.0.0",
        "passed": not any(issue["severity"] == "error" for issue in issues),
        "issues": issues,
        "metrics": {
            "content_fill_ratio_avg": round(sum(fill_ratios) / len(fill_ratios), 3) if fill_ratios else 0,
        },
    }
