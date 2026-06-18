from __future__ import annotations

import re
from typing import Any

from core.templates.page_patterns import page_pattern_specs


_PATTERN_SPECS = page_pattern_specs()
DATA_PATTERNS = {
    pattern_id
    for pattern_id, spec in _PATTERN_SPECS.items()
    if {
        "metric-grid",
        "table",
        "funnel",
    }
    & set(spec["components"])
}
RELATION_PATTERNS = {
    pattern_id
    for pattern_id, spec in _PATTERN_SPECS.items()
    if {
        "relation-map",
        "process-lanes",
        "loop",
    }
    & set(spec["components"])
    or any(
        term in layer
        for layer in spec.get("required_layers", [])
        for term in ("network", "relationship", "workflow", "track")
    )
}
PLACEHOLDER_PATTERNS = (
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"待补充|占位(?:符|内容)?"),
    re.compile(r"(?:结论|事项|指标|项目)\s*[：:]\s*(?:说明|描述)"),
    re.compile(r"MAIN\s+EVIDENCE\s+ASSET\s+MISSING", re.IGNORECASE),
)
TEXT_BUDGETS = {
    "title": 42,
    "takeaway": 78,
    "flow_node": 42,
    "insight": 72,
    "table_cell": 48,
    "timeline_description": 64,
    "compact_card": 90,
}


def _normalized_text(value: Any) -> str:
    return re.sub(
        r"[\s,，。、“”‘’：:；;（）()【】\[\]]+",
        "",
        str(value),
    ).lower()


def _rect_union_area(
    elements: list[dict[str, Any]],
    clip: dict[str, Any] | None = None,
) -> int:
    rectangles = []
    clip_left = int((clip or {}).get("x", -10**9))
    clip_top = int((clip or {}).get("y", -10**9))
    clip_right = clip_left + int((clip or {}).get("w", 2 * 10**9))
    clip_bottom = clip_top + int((clip or {}).get("h", 2 * 10**9))
    for item in elements:
        width = max(0, int(item.get("w", 0)))
        height = max(0, int(item.get("h", 0)))
        if width <= 0 or height <= 0:
            continue
        left = max(clip_left, int(item.get("x", 0)))
        top = max(clip_top, int(item.get("y", 0)))
        right = min(
            clip_right,
            int(item.get("x", 0)) + width,
        )
        bottom = min(
            clip_bottom,
            int(item.get("y", 0)) + height,
        )
        if right > left and bottom > top:
            rectangles.append((left, top, right, bottom))
    if not rectangles:
        return 0
    x_points = sorted({value for rect in rectangles for value in rect[::2]})
    area = 0
    for left, right in zip(x_points, x_points[1:]):
        if right <= left:
            continue
        intervals = sorted(
            (top, bottom)
            for rect_left, top, rect_right, bottom in rectangles
            if rect_left < right and rect_right > left
        )
        covered = 0
        current_start: int | None = None
        current_end: int | None = None
        for start, end in intervals:
            if current_start is None:
                current_start, current_end = start, end
            elif start > int(current_end):
                covered += int(current_end) - current_start
                current_start, current_end = start, end
            else:
                current_end = max(int(current_end), end)
        if current_start is not None and current_end is not None:
            covered += current_end - current_start
        area += (right - left) * covered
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


def _visible_text_elements(layout: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        item
        for item in layout.get("elements", [])
        if item.get("type") == "text"
        and not item.get("is_chrome")
        and not item.get("metric_exempt")
    ]


def _takeaway_text(slide: dict[str, Any]) -> str:
    for component in slide.get("components", []):
        if component.get("component_type") != "management-takeaway":
            continue
        content = component.get("content")
        if isinstance(content, dict):
            return str(content.get("text", ""))
        return str(component.get("text", ""))
    return ""


def _number_display_matches(
    display_as: str,
    matching_elements: list[dict[str, Any]],
) -> bool:
    if not matching_elements:
        return False
    element_ids = [
        str(item.get("element_id", "")).lower()
        for item in matching_elements
    ]
    if display_as == "metric_card":
        return any(
            "metric-value" in element_id
            or "chart-value" in element_id
            or "bar-value" in element_id
            for element_id in element_ids
        )
    if display_as == "table":
        return any(
            "cell-text" in element_id or "table" in element_id
            for element_id in element_ids
        )
    if display_as == "chart":
        return any(
            token in element_id
            for element_id in element_ids
            for token in ("chart-value", "bar-value", "funnel")
        )
    if display_as == "annotation":
        return any(
            token in element_id
            for element_id in element_ids
            for token in ("annotation", "callout", "label", "text")
        )
    return True


def _iter_strings(
    value: Any,
    path: str = "",
) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    if isinstance(value, str):
        result.append((path, value))
    elif isinstance(value, dict):
        for key, item in value.items():
            result.extend(
                _iter_strings(item, f"{path}.{key}" if path else str(key))
            )
    elif isinstance(value, list):
        for index, item in enumerate(value):
            result.extend(_iter_strings(item, f"{path}[{index}]"))
    return result


def _add_failure(
    failures: list[dict[str, Any]],
    *,
    slide_id: str,
    failure_type: str,
    message: str,
    repair_target: str,
    repair_parameters: dict[str, Any] | None = None,
) -> None:
    failures.append(
        {
            "failure_type": failure_type,
            "slide_id": slide_id,
            "message": message,
            "repair_target": repair_target,
            "repair_parameters": repair_parameters or {},
        }
    )


def _text_budget_key(element_id: str) -> str | None:
    lowered = element_id.lower()
    if lowered == "title-main" or lowered.endswith("-title-main"):
        return "title"
    if "takeaway" in lowered and (
        "text" in lowered or lowered.endswith("-compact")
    ):
        return "takeaway"
    if "insight" in lowered and not any(
        token in lowered for token in ("bg", "rule")
    ):
        return "insight"
    if "cell-text" in lowered or "header-text" in lowered:
        return "table_cell"
    if "compact" in lowered:
        return "compact_card"
    if any(
        token in lowered
        for token in ("-desc-", "step-body", "timeline-body")
    ):
        return "timeline_description"
    if any(
        token in lowered
        for token in (
            "node-text",
            "lane-text",
            "step-text",
            "-label-",
            "step-title",
        )
    ):
        return "flow_node"
    return None


def _has_asset_annotation(
    layout: dict[str, Any],
    asset_id: str,
    image: dict[str, Any],
) -> bool:
    if image.get("required_annotations"):
        return True
    for element in layout.get("elements", []):
        element_id = str(element.get("element_id", "")).lower()
        if element.get("asset_id") == asset_id and any(
            token in element_id
            for token in ("annotation", "callout", "label")
        ):
            return True
    return False


def _visual_metrics(
    layout_ir: dict[str, Any],
    layout: dict[str, Any],
    component_types: set[str | None],
) -> dict[str, Any]:
    safe = layout_ir.get("safe_area", {})
    safe_area = max(
        1,
        int(safe.get("w", 1)) * int(safe.get("h", 1)),
    )
    content = [
        item
        for item in layout.get("elements", [])
        if not item.get("is_chrome")
        and not item.get("metric_exempt")
        and not item.get("safe_area_exempt")
    ]
    text_elements = [
        item for item in content if item.get("type") == "text"
    ]
    visual_elements = [
        item
        for item in content
        if item.get("type") == "image"
        or (
            item.get("type") == "shape"
            and (
                any(
                    token in str(
                        item.get("element_id", "")
                    ).lower()
                    for token in (
                        "metric",
                        "cell",
                        "node",
                        "bar",
                        "funnel",
                        "lane",
                        "loop",
                        "matrix",
                        "frame",
                        "card",
                        "panel",
                        "image",
                        "timeline",
                    )
                )
                or (
                    str(item.get("element_id", "")).lower().endswith(
                        "-bg"
                    )
                    and int(item.get("w", 0))
                    * int(item.get("h", 0))
                    >= safe_area * 0.02
                )
            )
        )
    ]
    measurable_content = [
        item
        for item in content
        if item.get("type") not in {"connector", "svg_path"}
    ]
    text_area_ratio = _rect_union_area(text_elements, safe) / safe_area
    visual_ratio = _rect_union_area(visual_elements, safe) / safe_area
    fill_ratio = _rect_union_area(measurable_content, safe) / safe_area
    congestion_values = [
        len(_normalized_text(item.get("text", "")))
        / max(1, _text_capacity(item))
        for item in text_elements
        if item.get("text")
    ]
    text_congestion_score = max(congestion_values, default=0.0)
    return {
        "visual_dominance_ratio": round(visual_ratio, 3),
        "text_area_ratio": round(text_area_ratio, 3),
        "fill_ratio": round(fill_ratio, 3),
        "effective_visual_density": round(
            min(1.0, visual_ratio + text_area_ratio * 0.35),
            3,
        ),
        "text_congestion_score": round(text_congestion_score, 3),
        "has_main_visual": bool(visual_elements),
        "has_data_layer": bool(
            {
                "metric-grid",
                "table",
                "funnel",
                "matrix",
                "dv-bar",
                "chart",
            }
            & component_types
        ),
        "has_relationship_layer": bool(
            {
                "relation-map",
                "process-lanes",
                "loop",
                "sa-relation",
                "sa-process",
            }
            & component_types
        ),
        "readability_passed": text_congestion_score <= 1.15,
    }


def verify_page_quality(
    final_deck_json: dict[str, Any],
    layout_ir: dict[str, Any],
    render_verification: dict[str, Any],
) -> dict[str, Any]:
    layouts = {
        slide["slide_id"]: slide for slide in layout_ir.get("slides", [])
    }
    render_issues_by_slide: dict[str, list[dict[str, Any]]] = {}
    for issue in render_verification.get("issues", []):
        slide_id = issue.get("slide_id")
        if slide_id:
            render_issues_by_slide.setdefault(slide_id, []).append(issue)

    page_reviews = []
    for slide in final_deck_json.get("slides", []):
        slide_id = slide["slide_id"]
        layout = layouts.get(slide_id, {})
        component_types = {
            item.get("component_type")
            for item in slide.get("components", [])
        }
        element_types = {
            item.get("type") for item in layout.get("elements", [])
        }
        pattern = slide.get("page_pattern")
        hard_failures: list[dict[str, Any]] = []
        asset_checks: list[dict[str, Any]] = []
        number_checks: list[dict[str, Any]] = []
        page_role = slide.get("page_role")
        is_content_page = page_role not in {"cover", "section"}
        safe = layout_ir.get("safe_area", {})
        safe_area = max(
            1,
            int(safe.get("w", 1)) * int(safe.get("h", 1)),
        )

        required_assets = [
            dict(item) for item in slide.get("must_use_assets", [])
        ]
        required_asset_ids = {
            item.get("asset_id")
            for item in required_assets
            if item.get("asset_id")
        }
        visual_asset_refs = {
            item.get("asset_id"): item
            for item in slide.get("visual_asset_refs", [])
            if item.get("asset_id")
        }
        for item in slide.get("visual_asset_refs", []):
            asset_id = item.get("asset_id")
            if not item.get("must_preserve") or not asset_id:
                continue
            if asset_id not in required_asset_ids:
                required_assets.append(
                    {
                        "asset_id": asset_id,
                        "usage": item.get(
                            "recommended_role",
                            "main_evidence_image",
                        ),
                        "annotation_needed": bool(
                            item.get("required_annotations")
                        ),
                    }
                )
                required_asset_ids.add(asset_id)

        image_elements = [
            item
            for item in layout.get("elements", [])
            if item.get("type") == "image"
        ]
        images_by_asset_id = {
            item.get("asset_id"): item
            for item in image_elements
            if item.get("asset_id")
        }
        for required in required_assets:
            asset_id = str(required.get("asset_id", ""))
            expected_role = str(required.get("usage", ""))
            image = images_by_asset_id.get(asset_id)
            check = {
                "asset_id": asset_id,
                "expected_role": expected_role,
                "rendered": image is not None,
                "role_matched": False,
                "annotation_passed": False,
                "readability_passed": False,
                "passed": False,
            }
            if image is None:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="missing_must_use_asset",
                    message=f"必用素材未按 asset_id 渲染：{asset_id}",
                    repair_target="component_assembly",
                    repair_parameters={
                        "asset_id": asset_id,
                        "expected_role": expected_role,
                    },
                )
                asset_checks.append(check)
                continue

            actual_role = str(image.get("asset_role", ""))
            role_matched = (
                not expected_role or actual_role == expected_role
            )
            check["role_matched"] = role_matched
            if not role_matched:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="must_use_asset_role_mismatch",
                    message=(
                        f"素材 {asset_id} 的展示角色不匹配："
                        f"期望 {expected_role}，实际 {actual_role or '未标注'}。"
                    ),
                    repair_target="component_assembly",
                    repair_parameters={
                        "asset_id": asset_id,
                        "expected_role": expected_role,
                        "actual_role": actual_role,
                    },
                )

            annotation_needed = bool(
                required.get("annotation_needed")
                or visual_asset_refs.get(asset_id, {}).get(
                    "required_annotations"
                )
            )
            annotation_passed = (
                not annotation_needed
                or _has_asset_annotation(layout, asset_id, image)
            )
            check["annotation_passed"] = annotation_passed
            if not annotation_passed:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="must_use_asset_annotation_missing",
                    message=f"必用素材 {asset_id} 缺少要求的标注层。",
                    repair_target="page_visualization_planner",
                    repair_parameters={
                        "asset_id": asset_id,
                        "annotation_needed": True,
                    },
                )

            image_area_ratio = (
                max(0, int(image.get("w", 0)))
                * max(0, int(image.get("h", 0)))
                / safe_area
            )
            render_strategy = image.get("asset_render_strategy", {})
            if not isinstance(render_strategy, dict):
                render_strategy = {}
            strategy_name = str(
                render_strategy.get("strategy", "use_as_is")
            )
            readability_risk = str(
                render_strategy.get("readability_risk", "low")
            )
            original_width = int(
                image.get("original_pixel_width", 0) or 0
            )
            projected_scale = (
                int(image.get("w", 0)) / original_width
                if original_width
                else 1.0
            )
            readability_passed = not (
                expected_role == "main_evidence_image"
                and (
                    int(image.get("w", 0)) < 280
                    or int(image.get("h", 0)) < 160
                    or image_area_ratio < 0.1
                    or (
                        readability_risk == "high"
                        and strategy_name == "use_as_is"
                    )
                    or (
                        original_width >= 1600
                        and projected_scale < 0.32
                        and strategy_name == "use_as_is"
                    )
                )
            )
            check["image_area_ratio"] = round(image_area_ratio, 3)
            check["asset_render_strategy"] = strategy_name
            check["readability_risk"] = readability_risk
            check["projected_scale"] = round(projected_scale, 3)
            check["readability_passed"] = readability_passed
            if not readability_passed:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="must_use_asset_unreadable",
                    message=f"主证据素材 {asset_id} 的展示尺寸不足以阅读。",
                    repair_target="layout_repair",
                    repair_parameters={
                        "asset_id": asset_id,
                        "min_width": 280,
                        "min_height": 160,
                        "min_area_ratio": 0.1,
                        "actual_width": int(image.get("w", 0)),
                        "actual_height": int(image.get("h", 0)),
                        "actual_area_ratio": round(image_area_ratio, 3),
                        "asset_render_strategy": strategy_name,
                        "readability_risk": readability_risk,
                        "original_pixel_width": original_width,
                        "projected_scale": round(projected_scale, 3),
                    },
                )
            check["passed"] = (
                check["rendered"]
                and role_matched
                and annotation_passed
                and readability_passed
            )
            asset_checks.append(check)

        visible_text_elements = _visible_text_elements(layout)
        all_visible_text = " ".join(
            str(item.get("text", ""))
            for item in visible_text_elements
        )
        normalized_visible_text = _normalized_text(all_visible_text)
        for number in slide.get("must_show_numbers", []):
            number_id = str(number.get("number_id", ""))
            value = str(number.get("value", ""))
            unit = str(number.get("unit", ""))
            display_as = str(number.get("display_as", ""))
            normalized_value = _normalized_text(value)
            matching_elements = [
                item
                for item in visible_text_elements
                if normalized_value
                and normalized_value
                in _normalized_text(item.get("text", ""))
            ]
            value_present = bool(matching_elements)
            unit_present = (
                not unit
                or _normalized_text(unit) in normalized_visible_text
            )
            display_matched = _number_display_matches(
                display_as,
                matching_elements,
            )
            check = {
                "number_id": number_id,
                "value": value,
                "unit": unit,
                "display_as": display_as,
                "value_present": value_present,
                "unit_present": unit_present,
                "display_matched": display_matched,
                "matched_element_ids": [
                    item.get("element_id") for item in matching_elements
                ],
                "passed": (
                    value_present and unit_present and display_matched
                ),
            }
            number_checks.append(check)
            parameters = {
                "number_id": number_id,
                "value": value,
                "unit": unit,
                "display_as": display_as,
            }
            if not value_present:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="missing_must_show_number",
                    message=f"关键数字未上屏：{number_id}={value}",
                    repair_target="component_assembly",
                    repair_parameters=parameters,
                )
            elif not unit_present:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="must_show_number_unit_missing",
                    message=f"关键数字 {number_id} 缺少单位 {unit}。",
                    repair_target="component_assembly",
                    repair_parameters=parameters,
                )
            elif not display_matched:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="must_show_number_display_mismatch",
                    message=(
                        f"关键数字 {number_id} 未按 {display_as} 展示。"
                    ),
                    repair_target="page_visualization_planner",
                    repair_parameters={
                        **parameters,
                        "matched_element_ids": check[
                            "matched_element_ids"
                        ],
                    },
                )

        for requirement in slide.get(
            "visual_asset_requirements", []
        ):
            if not requirement.get("entity_name"):
                continue
            entity_name = str(requirement["entity_name"])
            entity_visible = (
                _normalized_text(entity_name)
                in normalized_visible_text
                or any(
                    item.get("entity_id")
                    == requirement.get("entity_id")
                    for item in layout.get("elements", [])
                )
            )
            if not entity_visible:
                _add_failure(
                    hard_failures,
                    slide_id=slide_id,
                    failure_type="key_entity_visual_missing",
                    message=f"关键实体 {entity_name} 未进入页面视觉层。",
                    repair_target="page_visualization_planner",
                    repair_parameters={
                        "entity_id": requirement.get("entity_id"),
                        "entity_name": entity_name,
                        "required_role": requirement.get(
                            "required_role", "legend"
                        ),
                        "fallback": requirement.get(
                            "fallback", "text_badge"
                        ),
                    },
                )

        if (
            is_content_page
            and pattern
            and "management-takeaway" not in component_types
        ):
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="missing_management_takeaway",
                message="正文页缺少管理层结论条。",
                repair_target="page_visualization_planner",
                repair_parameters={
                    "required_component_type": "management-takeaway"
                },
            )

        if pattern in DATA_PATTERNS and not (
            {"metric-grid", "table", "funnel", "matrix"} & component_types
        ):
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="missing_data_viz",
                message="数据型页面没有数字卡、表格、漏斗或矩阵。",
                repair_target="page_visualization_planner",
                repair_parameters={
                    "accepted_component_types": [
                        "metric-grid",
                        "table",
                        "funnel",
                        "matrix",
                    ]
                },
            )

        if (
            pattern in RELATION_PATTERNS
            or slide.get("relationship_graph_required")
        ) and not (
            {
                "relation-map",
                "process-lanes",
                "loop",
                "image-panel",
            }
            & component_types
        ):
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="missing_relationship_graph",
                message="关系型页面没有关系图、双轨、闭环或证据图。",
                repair_target="page_visualization_planner",
                repair_parameters={
                    "relationship_graph_required": True
                },
            )

        title = str(slide.get("title", ""))
        title_diagnosis = slide.get("title_problem_diagnosis", {})
        takeaway = _takeaway_text(slide)
        title_takeaway_duplicate = bool(
            title
            and takeaway
            and _normalized_text(title) == _normalized_text(takeaway)
        )
        title_assessment = {
            "is_topic_only": bool(
                title_diagnosis.get("is_topic_only")
                or slide.get("title_type") == "topic"
            ),
            "is_assertion": bool(
                title_diagnosis.get("has_assertion")
                or slide.get("title_type") in {"assertion", "decision"}
            ),
            "has_decision_relevance": bool(
                title_diagnosis.get("has_decision_relevance")
                or slide.get("title_type") == "decision"
            ),
            "has_accent_segments": bool(slide.get("title_segments")),
            "title_takeaway_duplicate": title_takeaway_duplicate,
        }
        if is_content_page and (
            not title
            or len(title) <= 8
            or len(title) > TEXT_BUDGETS["title"]
            or title_assessment["is_topic_only"]
        ):
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="title_too_weak",
                message="标题不是合格的两行内管理层判断句。",
                repair_target="title_refiner",
                repair_parameters={
                    "title": title,
                    "max_length": TEXT_BUDGETS["title"],
                    "assessment": title_assessment,
                },
            )
        if is_content_page and not title_assessment["has_accent_segments"]:
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="title_accent_missing",
                message="正文页标题缺少强调分段。",
                repair_target="title_refiner",
                repair_parameters={"title": title},
            )
        if title_takeaway_duplicate:
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="title_takeaway_duplicate",
                message="标题与管理层结论条重复。",
                repair_target="title_refiner",
                repair_parameters={
                    "title": title,
                    "takeaway": takeaway,
                },
            )

        metric_values = []
        for component in slide.get("components", []):
            if component.get("component_type") != "metric-grid":
                continue
            content = component.get("content")
            if not isinstance(content, dict):
                content = component
            for metric in content.get("metrics", []):
                if isinstance(metric, dict) and metric.get("value"):
                    metric_values.append(
                        _normalized_text(metric.get("value"))
                    )
        for component in slide.get("components", []):
            if component.get("component_type") not in {
                "insight-cards",
                "insight-panel",
            }:
                continue
            content = component.get("content")
            if not isinstance(content, dict):
                content = component
            for item in content.get("items", []):
                insight_text = (
                    f"{item.get('title', '')}{item.get('body', '')}"
                    if isinstance(item, dict)
                    else str(item)
                )
                normalized_insight = _normalized_text(insight_text)
                repeated_values = [
                    value
                    for value in metric_values
                    if value and value in normalized_insight
                ]
                has_judgement = any(
                    term in insight_text
                    for term in (
                        "表明",
                        "说明",
                        "意味着",
                        "反映",
                        "建议",
                        "需要",
                        "仍需",
                        "但",
                    )
                )
                if repeated_values and not has_judgement:
                    _add_failure(
                        hard_failures,
                        slide_id=slide_id,
                        failure_type="metric_repeated_as_insight",
                        message="洞察卡只是重复 KPI，没有形成新判断。",
                        repair_target="component_assembly",
                        repair_parameters={
                            "insight_text": insight_text,
                            "repeated_values": repeated_values,
                        },
                    )
                    break

        placeholder_findings = []
        strings_to_check = [
            ("title", title),
            *_iter_strings(slide.get("components", []), "components"),
            *[
                (
                    f"layout.elements.{item.get('element_id', '')}",
                    str(item.get("text", "")),
                )
                for item in visible_text_elements
                if item.get("text")
            ],
        ]
        for source, text in strings_to_check:
            if any(pattern_.search(text) for pattern_ in PLACEHOLDER_PATTERNS):
                placeholder_findings.append(
                    {"source": source, "text": text[:120]}
                )
        if placeholder_findings:
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="placeholder_content",
                message="页面包含占位内容，禁止进入交付。",
                repair_target="component_assembly",
                repair_parameters={
                    "findings": placeholder_findings[:8]
                },
            )

        text_budget_violations = []
        for element in visible_text_elements:
            budget_key = _text_budget_key(
                str(element.get("element_id", ""))
            )
            if not budget_key:
                continue
            text_length = len(_normalized_text(element.get("text", "")))
            budget = TEXT_BUDGETS[budget_key]
            if text_length <= budget:
                continue
            violation = {
                "element_id": element.get("element_id"),
                "budget_type": budget_key,
                "actual_length": text_length,
                "max_length": budget,
            }
            text_budget_violations.append(violation)
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="text_budget_exceeded",
                message=(
                    f"元素 {element.get('element_id')} 超出"
                    f" {budget_key} 文本预算。"
                ),
                repair_target="component_assembly",
                repair_parameters=violation,
            )

        for issue in render_issues_by_slide.get(slide_id, []):
            code = str(issue.get("code", "")).upper()
            content_blocker = any(
                token in code
                for token in (
                    "OVERFLOW",
                    "CLIPPING",
                    "FONT_TOO_SMALL",
                    "PLACEHOLDER",
                )
            )
            if (
                issue.get("severity") != "error"
                and not content_blocker
            ):
                continue
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type=code.lower(),
                message=f"渲染检查失败：{code}",
                repair_target="layout_repair",
                repair_parameters={
                    key: value
                    for key, value in issue.items()
                    if key not in {"severity", "slide_id"}
                },
            )

        visual_metrics = _visual_metrics(
            layout_ir,
            layout,
            component_types,
        )
        visual_element_count = len(
            [
                item
                for item in layout.get("elements", [])
                if item.get("type")
                in {"shape", "image", "connector", "svg_path"}
                and not item.get("is_chrome")
            ]
        )
        too_much_text = bool(text_budget_violations) or (
            len(visible_text_elements) > max(16, visual_element_count * 4)
            and visual_metrics["text_area_ratio"]
            > visual_metrics["visual_dominance_ratio"]
        )
        if visual_metrics["text_congestion_score"] > 1.15:
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="text_congestion",
                message="文本容量超过文本框可读上限。",
                repair_target="layout_repair",
                repair_parameters={
                    "text_congestion_score": visual_metrics[
                        "text_congestion_score"
                    ],
                    "max_score": 1.15,
                },
            )
        if too_much_text:
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="too_much_text",
                message="页面文字密度过高，必须压缩或拆分。",
                repair_target="component_assembly",
                repair_parameters={
                    "text_element_count": len(visible_text_elements),
                    "visual_element_count": visual_element_count,
                    "text_area_ratio": visual_metrics["text_area_ratio"],
                    "visual_dominance_ratio": visual_metrics[
                        "visual_dominance_ratio"
                    ],
                },
            )

        if is_content_page and (
            visual_metrics["fill_ratio"] < 0.18
            or visual_metrics["fill_ratio"] > 0.95
        ):
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="severe_fill_ratio",
                message="页面填充率严重偏离可读范围。",
                repair_target="layout_repair",
                repair_parameters={
                    "fill_ratio": visual_metrics["fill_ratio"],
                    "accepted_range": [0.18, 0.95],
                },
            )

        visual_target = float(
            slide.get("visual_dominance_ratio_target", 0) or 0
        )
        if (
            is_content_page
            and pattern
            and "text_only_slide"
            in slide.get("forbidden_degradation", [])
            and visual_metrics["visual_dominance_ratio"] + 0.12
            < visual_target
        ):
            _add_failure(
                hard_failures,
                slide_id=slide_id,
                failure_type="visual_dominance_below_target",
                message="页面视觉面积占比未达到页面模式要求。",
                repair_target="page_visualization_planner",
                repair_parameters={
                    "target": visual_target,
                    "actual": visual_metrics[
                        "visual_dominance_ratio"
                    ],
                    "tolerance": 0.12,
                },
            )

        text_element_count = len(
            [
                item
                for item in layout.get("elements", [])
                if item.get("type") == "text"
                and not item.get("is_chrome")
            ]
        )
        passed = not hard_failures
        information_fidelity_passed = all(
            item["passed"] for item in [*asset_checks, *number_checks]
        )
        page_reviews.append(
            {
                "schema_version": "1.0.0",
                "role": "page_quality_critic",
                "slide_id": slide_id,
                "passed": passed,
                "decision": "approve" if passed else "regenerate_required",
                "hard_failures": hard_failures,
                "scores": {
                    "title_quality_score": (
                        5
                        if not title_assessment["is_topic_only"]
                        and not title_takeaway_duplicate
                        and len(title) <= TEXT_BUDGETS["title"]
                        else 2
                    ),
                    "information_fidelity_score": (
                        5 if information_fidelity_passed else 1
                    ),
                    "visual_richness_score": (
                        5
                        if visual_metrics["visual_dominance_ratio"]
                        >= max(0.35, visual_target - 0.12)
                        else 2
                    ),
                    "composition_complexity_score": (
                        5 if len(component_types) >= 3 else 3
                    ),
                    "data_density_score": 4,
                    "asset_usage_score": (
                        5
                        if all(
                            item["passed"] for item in asset_checks
                        )
                        else 1
                    ),
                    "readability_score": (
                        5 if visual_metrics["readability_passed"] else 1
                    ),
                    "executive_clarity_score": 5 if len(title) > 8 else 2,
                    "pptx_feasibility_score": (
                        5
                        if "image" not in element_types or image_elements
                        else 4
                    ),
                },
                "text_vs_visual_assessment": {
                    "visual_element_count": visual_element_count,
                    "text_element_count": text_element_count,
                    "too_much_text": too_much_text,
                    "text_budget_violations": text_budget_violations,
                },
                "title_quality_assessment": title_assessment,
                "visual_metrics": visual_metrics,
                "asset_checks": asset_checks,
                "number_checks": number_checks,
                "checked_rules": [
                    "must_use_asset_id",
                    "must_use_asset_role",
                    "must_use_asset_annotation",
                    "must_use_asset_readability",
                    "must_show_number_value",
                    "must_show_number_unit",
                    "must_show_number_display_role",
                    "placeholder_content",
                    "title_quality",
                    "title_takeaway_redundancy",
                    "component_text_budget",
                    "text_congestion",
                    "visual_dominance_ratio",
                    "fill_ratio",
                    "render_overflow_and_clipping",
                ],
                "approved_for_render": passed,
                "approved_for_pptx_export": passed,
            }
        )
    return {
        "schema_version": "1.0.0",
        "passed": all(item["passed"] for item in page_reviews),
        "decision": (
            "approve"
            if all(item["passed"] for item in page_reviews)
            else "regenerate_required"
        ),
        "rerun_required": any(not item["passed"] for item in page_reviews),
        "pages": page_reviews,
    }


def build_layout_repair_plan(
    quality_report: dict[str, Any],
) -> dict[str, Any]:
    actions = []
    action_type_by_target = {
        "title_refiner": "regenerate_title",
        "component_assembly": "regenerate_component",
        "page_visualization_planner": "replan_visual",
        "layout_repair": "repair_layout",
    }
    for page_index, page in enumerate(
        quality_report.get("pages", [])
    ):
        for index, failure in enumerate(
            page.get("hard_failures", []), start=1
        ):
            target_stage = failure.get(
                "repair_target", "layout_repair"
            )
            failure_type = str(failure.get("failure_type", ""))
            action_type = action_type_by_target.get(
                target_stage,
                "repair_layout",
            )
            if failure_type in {
                "missing_must_use_asset",
                "must_use_asset_role_mismatch",
                "must_use_asset_annotation_missing",
                "must_use_asset_unreadable",
                "key_entity_visual_missing",
            }:
                action_type = "replan_visual"
            if (
                failure_type == "too_much_text"
                and int(
                    failure.get("repair_parameters", {}).get(
                        "text_element_count", 0
                    )
                )
                > 28
            ):
                action_type = "split_slide"
            actions.append(
                {
                    "action_id": f"{page['slide_id']}-repair-{index:02d}",
                    "slide_id": page["slide_id"],
                    "action_type": action_type,
                    "failure_type": failure_type,
                    "target_stage": target_stage,
                    "target_pointer": f"/slides/{page_index}",
                    "target_slide_id": page["slide_id"],
                    "priority": "P0",
                    "instruction": failure.get("message", ""),
                    "parameters": failure.get(
                        "repair_parameters", {}
                    ),
                    "expected_outcome": (
                        f"clear:{failure.get('failure_type', 'quality_gate')}"
                    ),
                    "requires_regeneration": True,
                }
            )
    return {
        "schema_version": "1.0.0",
        "repair_decision": (
            "no_repair_needed" if not actions else "send_back_and_regenerate"
        ),
        "repair_actions": actions,
        "post_repair_validation_required": [
            "page_quality_critic_second_pass",
            "overflow_check",
            "overlap_check",
            "chrome_check",
            "readability_check",
        ],
    }
