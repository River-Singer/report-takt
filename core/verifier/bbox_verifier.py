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
    rectangles = [
        (
            int(item["x"]),
            int(item["y"]),
            int(item["x"]) + max(0, int(item["w"])),
            int(item["y"]) + max(0, int(item["h"])),
        )
        for item in elements
        if int(item.get("w", 0)) > 0 and int(item.get("h", 0)) > 0
    ]
    x_points = sorted(
        {value for rectangle in rectangles for value in rectangle[::2]}
    )
    area = 0
    for left, right in zip(x_points, x_points[1:]):
        intervals = sorted(
            (top, bottom)
            for rect_left, top, rect_right, bottom in rectangles
            if rect_left < right and rect_right > left
        )
        covered = 0
        start = None
        end = None
        for top, bottom in intervals:
            if start is None:
                start, end = top, bottom
            elif top > int(end):
                covered += int(end) - start
                start, end = top, bottom
            else:
                end = max(int(end), bottom)
        if start is not None and end is not None:
            covered += end - start
        area += max(0, right - left) * covered
    return area


def _text_capacity(element: dict[str, Any]) -> int:
    font_px = float(element.get("style", {}).get("font_px") or 12)
    columns = max(
        1,
        int(float(element.get("w", 0)) / max(1.0, font_px * 0.58)),
    )
    lines = max(
        1,
        int(float(element.get("h", 0)) / max(1.0, font_px * 1.25)),
    )
    return columns * lines


def _point_in_rect(
    point: tuple[int, int],
    rectangle: dict[str, Any],
) -> bool:
    return (
        int(rectangle.get("x", 0))
        <= point[0]
        <= int(rectangle.get("x", 0)) + int(rectangle.get("w", 0))
        and int(rectangle.get("y", 0))
        <= point[1]
        <= int(rectangle.get("y", 0)) + int(rectangle.get("h", 0))
    )


def _segment_intersects_rect(
    start: tuple[int, int],
    end: tuple[int, int],
    rectangle: dict[str, Any],
) -> bool:
    left = int(rectangle.get("x", 0))
    top = int(rectangle.get("y", 0))
    right = left + int(rectangle.get("w", 0))
    bottom = top + int(rectangle.get("h", 0))
    if max(start[0], end[0]) < left or min(start[0], end[0]) > right:
        return False
    if max(start[1], end[1]) < top or min(start[1], end[1]) > bottom:
        return False
    if start[0] == end[0]:
        return left <= start[0] <= right
    if start[1] == end[1]:
        return top <= start[1] <= bottom
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    for x in (left, right):
        ratio = (x - start[0]) / dx
        if 0 <= ratio <= 1:
            y = start[1] + ratio * dy
            if top <= y <= bottom:
                return True
    for y in (top, bottom):
        ratio = (y - start[1]) / dy
        if 0 <= ratio <= 1:
            x = start[0] + ratio * dx
            if left <= x <= right:
                return True
    return False


def _connector_segments(
    element: dict[str, Any],
) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    if element.get("type") == "svg_path":
        origin_x = int(element.get("x", 0))
        origin_y = int(element.get("y", 0))
        points = [
            (
                origin_x + int(point.get("x", 0)),
                origin_y + int(point.get("y", 0)),
            )
            for point in element.get("points", [])
        ]
    else:
        points = [
            (int(element.get("x", 0)), int(element.get("y", 0))),
            (
                int(element.get("x", 0)) + int(element.get("w", 0)),
                int(element.get("y", 0)) + int(element.get("h", 0)),
            ),
        ]
    return list(zip(points, points[1:]))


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
            if (
                element.get("type") == "text"
                and not element.get("metric_exempt")
                and element.get("text")
            ):
                capacity = _text_capacity(element)
                text_length = len(
                    "".join(str(element["text"]).split())
                )
                congestion = text_length / max(1, capacity)
                if congestion > 1.45:
                    issues.append(
                        {
                            "severity": "error",
                            "code": "TEXT_CLIPPING",
                            "slide_id": slide["slide_id"],
                            "element_id": element["element_id"],
                            "congestion_score": round(congestion, 3),
                        }
                    )
                if (
                    any(
                        token in str(element["element_id"]).lower()
                        for token in (
                            "node-text",
                            "lane-text",
                            "step-text",
                            "step-body",
                        )
                    )
                    and congestion > 1.0
                ):
                    issues.append(
                        {
                            "severity": "error",
                            "code": "NODE_CONGESTION",
                            "slide_id": slide["slide_id"],
                            "element_id": element["element_id"],
                            "congestion_score": round(congestion, 3),
                        }
                    )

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

        protected = [
            item
            for item in content_elements
            if item.get("type") in {"text", "image"}
            and not item.get("metric_exempt")
        ]
        for connector in [
            item
            for item in content_elements
            if item.get("type") in {"connector", "svg_path"}
            and bool(item.get("style", {}).get("arrow"))
        ]:
            crossed = []
            for start, end in _connector_segments(connector):
                for protected_item in protected:
                    if (
                        _point_in_rect(start, protected_item)
                        or _point_in_rect(end, protected_item)
                    ):
                        continue
                    if _segment_intersects_rect(
                        start,
                        end,
                        protected_item,
                    ):
                        crossed.append(protected_item["element_id"])
            if crossed:
                issues.append(
                    {
                        "severity": "error",
                        "code": "CONNECTOR_CROSSES_CONTENT",
                        "slide_id": slide["slide_id"],
                        "element_id": connector["element_id"],
                        "crossed_element_ids": sorted(set(crossed)),
                    }
                )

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
