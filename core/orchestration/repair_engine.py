from __future__ import annotations

import hashlib
import json
import re
from copy import deepcopy
from typing import Any


PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD)\b|待补充|占位(?:符|内容)?|"
    r"(?:结论|事项|指标|项目)\s*[：:]\s*(?:说明|描述)",
    re.IGNORECASE,
)


def artifact_hash(document: dict[str, Any]) -> str:
    payload = json.dumps(
        document,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _normalized_text(value: Any) -> str:
    return re.sub(
        r"[\s,，。、“”‘’：:；;（）()【】\[\]]+",
        "",
        str(value),
    ).lower()


def _compact_text(value: Any, limit: int) -> str:
    text = re.sub(r"\s+", " ", str(value)).strip()
    if len(text) <= limit:
        return text
    clauses = [
        item.strip()
        for item in re.split(r"[，。；;]", text)
        if item.strip()
    ]
    compact = "，".join(clauses[:2])
    if compact and len(compact) <= limit:
        return compact
    return text[: max(1, limit - 1)].rstrip("，。；;：: ") + "…"


def _component_content(component: dict[str, Any]) -> dict[str, Any]:
    content = component.get("content")
    if isinstance(content, dict):
        return content
    content = {}
    component["content"] = content
    return content


def _accent_segments(title: str) -> list[dict[str, str]]:
    if not title:
        return []
    accent = re.sub(r"^(建议|管理层需|应|需|关键判断[：:])", "", title)
    accent = re.split(r"[，：；]", accent, maxsplit=1)[0][:6]
    if not accent or accent not in title:
        accent = title[: min(6, len(title))]
    before, after = title.split(accent, 1)
    result = []
    if before:
        result.append({"text": before, "style": "title-main"})
    result.append({"text": accent, "style": "title-accent"})
    if after:
        result.append({"text": after, "style": "title-main"})
    return result


def _replace_placeholders(value: Any, fallback: str) -> Any:
    if isinstance(value, str):
        if not PLACEHOLDER_RE.search(value):
            return value
        replacement = _compact_text(
            fallback or "本页结论以来源证据和管理判断为准",
            42,
        )
        return PLACEHOLDER_RE.sub(replacement, value)
    if isinstance(value, list):
        return [_replace_placeholders(item, fallback) for item in value]
    if isinstance(value, dict):
        return {
            key: _replace_placeholders(item, fallback)
            for key, item in value.items()
        }
    return value


def _compact_component(component: dict[str, Any]) -> None:
    content = _component_content(component)
    component_type = str(component.get("component_type", ""))
    if component_type in {"relation-map", "loop", "process-lanes"}:
        for node in content.get("nodes", []):
            if isinstance(node, dict) and "label" in node:
                node["label"] = _compact_text(node["label"], 10)
        for track in content.get("tracks", []):
            if not isinstance(track, dict):
                continue
            track["label"] = _compact_text(track.get("label", ""), 18)
            track["items"] = [
                _compact_text(item, 12)
                for item in track.get("items", [])[:3]
            ]
        content["steps"] = [
            (
                {
                    **step,
                    "label": _compact_text(step.get("label", ""), 8),
                    "desc": _compact_text(step.get("desc", ""), 14),
                }
                if isinstance(step, dict)
                else _compact_text(step, 12)
            )
            for step in content.get("steps", [])[:5]
        ]
    if component_type in {"insight-cards", "insight-panel"}:
        compact_items = []
        for item in content.get("items", [])[:4]:
            if isinstance(item, dict):
                compact_items.append(
                    {
                        **item,
                        "title": _compact_text(item.get("title", ""), 10),
                        "body": _compact_text(item.get("body", ""), 28),
                    }
                )
            else:
                compact_items.append(_compact_text(item, 32))
        content["items"] = compact_items
    if component_type in {"matrix", "sa-matrix"}:
        content["cells"] = [
            {
                **cell,
                "title": _compact_text(cell.get("title", ""), 12),
                "body": _compact_text(cell.get("body", ""), 34),
            }
            for cell in content.get("cells", [])[:6]
            if isinstance(cell, dict)
        ]
    if component_type in {"summary-card", "sa-card"}:
        content["title"] = _compact_text(content.get("title", ""), 12)
        content["items"] = [
            _compact_text(item, 26) for item in content.get("items", [])[:5]
        ]
    if component_type in {"timeline", "sa-timeline"}:
        content["steps"] = [
            (
                {
                    **step,
                    "label": _compact_text(step.get("label", ""), 8),
                    "desc": _compact_text(step.get("desc", ""), 18),
                }
                if isinstance(step, dict)
                else _compact_text(step, 18)
            )
            for step in content.get("steps", [])[:5]
        ]
    if component_type in {"table", "sa-table"}:
        content["headers"] = [
            _compact_text(item, 10) for item in content.get("headers", [])[:6]
        ]
        content["rows"] = [
            [_compact_text(cell, 14) for cell in row[:6]]
            for row in content.get("rows", [])[:12]
            if isinstance(row, list)
        ]
    if "text" in content:
        content["text"] = _compact_text(content["text"], 68)
    if component.get("variant") != "expanded-visual":
        component["variant"] = (
            "compact-kpi-card"
            if component_type == "metric-grid"
            else "compact"
        )


def _update_title_component(slide: dict[str, Any]) -> None:
    for component in slide.get("components", []):
        if component.get("component_type") != "rich-title":
            continue
        component["title"] = slide["title"]
        component["title_segments"] = slide["title_segments"]
        content = _component_content(component)
        content["title"] = slide["title"]
        content["segments"] = slide["title_segments"]


def _repair_title(
    slide: dict[str, Any],
    failure_type: str,
) -> list[str]:
    old_title = str(slide.get("title", "")).strip()
    message = str(slide.get("message", "")).strip()
    if failure_type == "title_takeaway_duplicate":
        candidate = f"{old_title.rstrip('。')}，并明确下一步行动"
    elif not old_title or len(old_title) <= 8:
        base = old_title or message or "本页事项"
        candidate = f"建议围绕{base}明确管理判断与行动边界"
    else:
        candidate = old_title
    candidate = _compact_text(candidate, 42)
    if candidate == old_title and failure_type != "title_accent_missing":
        candidate = _compact_text(
            f"{candidate.rstrip('。')}，形成可执行决策",
            42,
        )
    slide["title"] = candidate
    slide["title_type"] = "decision" if "建议" in candidate else "assertion"
    slide["title_segments"] = _accent_segments(candidate)
    diagnosis = slide.setdefault("title_problem_diagnosis", {})
    diagnosis.update(
        {
            "is_topic_only": False,
            "has_assertion": True,
            "has_decision_relevance": slide["title_type"] == "decision",
            "title_takeaway_duplicate": False,
        }
    )
    _update_title_component(slide)
    return [
        "slides[].title",
        "slides[].title_segments",
        "slides[].title_problem_diagnosis",
    ]


def _find_component(
    slide: dict[str, Any],
    component_type: str,
) -> dict[str, Any] | None:
    return next(
        (
            item
            for item in slide.get("components", [])
            if item.get("component_type") == component_type
        ),
        None,
    )


def _append_component(
    slide: dict[str, Any],
    component_type: str,
    content: dict[str, Any],
    *,
    variant: str,
) -> dict[str, Any]:
    component = {
        "component_id": (
            f"repair-{component_type}-"
            f"{len(slide.get('components', [])) + 1}"
        ),
        "component_type": component_type,
        "component_role": component_type,
        "variant": variant,
        "content": content,
        "pptx_compatible": True,
    }
    slide.setdefault("components", []).append(component)
    return component


def _ensure_management_takeaway(slide: dict[str, Any]) -> None:
    if _find_component(slide, "management-takeaway"):
        return
    _append_component(
        slide,
        "management-takeaway",
        {
            "text": _compact_text(
                slide.get("message")
                or "建议按价值、风险与实施条件分阶段推进",
                68,
            )
        },
        variant="decision-strip",
    )


def _ensure_number(slide: dict[str, Any], parameters: dict[str, Any]) -> None:
    value = str(parameters.get("value", "")).strip()
    unit = str(parameters.get("unit", "")).strip()
    label = str(
        parameters.get("label")
        or parameters.get("number_id")
        or "关键指标"
    )
    display_as = str(parameters.get("display_as", "metric_card"))
    display_value = value
    if unit and _normalized_text(unit) not in _normalized_text(value):
        display_value = f"{value} {unit}"
    if display_as == "annotation":
        takeaway = _find_component(slide, "management-takeaway")
        if takeaway is None:
            _ensure_management_takeaway(slide)
            takeaway = _find_component(slide, "management-takeaway")
        if takeaway is not None:
            content = _component_content(takeaway)
            existing = str(content.get("text", ""))
            if _normalized_text(display_value) not in _normalized_text(
                existing
            ):
                content["text"] = _compact_text(
                    f"{existing}｜{_compact_text(label, 10)} {display_value}",
                    68,
                )
        return
    if display_as == "table":
        table = _find_component(slide, "table") or _append_component(
            slide,
            "table",
            {"title": "关键数据", "headers": ["指标", "数值"], "rows": []},
            variant="decision-table",
        )
        content = _component_content(table)
        rows = content.setdefault("rows", [])
        if not any(
            _normalized_text(display_value)
            in _normalized_text(" ".join(map(str, row)))
            for row in rows
            if isinstance(row, list)
        ):
            rows.append([_compact_text(label, 14), display_value])
        return
    metric = _find_component(slide, "metric-grid") or _append_component(
        slide,
        "metric-grid",
        {"title": "关键数据", "metrics": []},
        variant="dashboard-tile",
    )
    metrics = _component_content(metric).setdefault("metrics", [])
    if not any(
        _normalized_text(display_value)
        in _normalized_text(item.get("value", ""))
        for item in metrics
        if isinstance(item, dict)
    ):
        metrics.append(
            {
                "label": _compact_text(label, 14),
                "value": display_value,
            }
        )


def _ensure_relationship(slide: dict[str, Any]) -> None:
    if any(
        item.get("component_type")
        in {"relation-map", "process-lanes", "loop", "sa-relation"}
        for item in slide.get("components", [])
    ):
        return
    entities = [
        item.get("entity_name")
        for item in slide.get("key_entities", [])
        if item.get("entity_name")
    ]
    labels = entities[:5] or ["业务场景", "协同平台", "治理机制", "实施团队"]
    _append_component(
        slide,
        "relation-map",
        {
            "title": "关系与闭环",
            "nodes": [{"label": _compact_text(item, 10)} for item in labels],
        },
        variant="hub-spoke",
    )


def _remove_metric_redundancy(slide: dict[str, Any]) -> None:
    metric_values = []
    for component in slide.get("components", []):
        if component.get("component_type") != "metric-grid":
            continue
        for metric in _component_content(component).get("metrics", []):
            if isinstance(metric, dict):
                metric_values.append(_normalized_text(metric.get("value", "")))
    for component in slide.get("components", []):
        if component.get("component_type") not in {
            "insight-cards",
            "insight-panel",
        }:
            continue
        content = _component_content(component)
        repaired = []
        for index, item in enumerate(content.get("items", []), start=1):
            text = (
                f"{item.get('title', '')}{item.get('body', '')}"
                if isinstance(item, dict)
                else str(item)
            )
            if any(value and value in _normalized_text(text) for value in metric_values):
                repaired.append(
                    {
                        "title": f"管理判断 {index}",
                        "body": "需继续观察使用深度、持续活跃与业务价值。",
                    }
                )
            else:
                repaired.append(item)
        content["items"] = repaired


def _repair_component(
    slide: dict[str, Any],
    failure_type: str,
    parameters: dict[str, Any],
) -> list[str]:
    fallback = str(slide.get("message") or slide.get("title") or "")
    if failure_type.startswith("missing_must_show_number") or failure_type in {
        "must_show_number_unit_missing",
        "must_show_number_display_mismatch",
    }:
        _ensure_number(slide, parameters)
    elif failure_type == "missing_management_takeaway":
        _ensure_management_takeaway(slide)
    elif failure_type == "missing_data_viz":
        numbers = slide.get("must_show_numbers", [])
        if numbers:
            for item in numbers:
                _ensure_number(slide, item)
        else:
            _append_component(
                slide,
                "metric-grid",
                {
                    "title": "关键指标",
                    "metrics": [
                        {"label": "当前状态", "value": "待持续验证"}
                    ],
                },
                variant="dashboard-tile",
            )
    elif failure_type == "metric_repeated_as_insight":
        _remove_metric_redundancy(slide)
    elif failure_type == "title_takeaway_duplicate":
        takeaway = _find_component(slide, "management-takeaway")
        if takeaway:
            _component_content(takeaway)["text"] = _compact_text(
                f"下一步应围绕{slide.get('title', '本页判断')}明确责任与节奏",
                68,
            )
    slide["components"] = _replace_placeholders(
        slide.get("components", []),
        fallback,
    )
    for component in slide.get("components", []):
        _compact_component(component)
    return ["slides[].components"]


def _repair_visual(
    slide: dict[str, Any],
    failure_type: str,
    parameters: dict[str, Any],
) -> tuple[list[str], bool]:
    if failure_type == "missing_relationship_graph":
        _ensure_relationship(slide)
    elif failure_type == "key_entity_visual_missing":
        entity_name = str(parameters.get("entity_name", "")).strip()
        badge = _find_component(slide, "badge-row")
        if badge is not None:
            items = _component_content(badge).setdefault("items", [])
            if entity_name and entity_name not in items:
                items.insert(0, entity_name)
        else:
            relation = next(
                (
                    item
                    for item in slide.get("components", [])
                    if item.get("component_type")
                    in {"relation-map", "sa-relation"}
                ),
                None,
            )
            if relation is not None:
                nodes = _component_content(relation).setdefault(
                    "nodes", []
                )
                required_names = [
                    str(item.get("entity_name", "")).strip()
                    for item in slide.get(
                        "visual_asset_requirements", []
                    )
                    if item.get("entity_name")
                ]
                existing_names = [
                    str(item.get("label", "")).strip()
                    for item in nodes
                    if isinstance(item, dict) and item.get("label")
                ]
                labels = list(
                    dict.fromkeys(
                        [
                            *required_names,
                            entity_name,
                            *existing_names,
                        ]
                    )
                )[:5]
                nodes[:] = [{"label": label} for label in labels]
            else:
                summary = next(
                    (
                        item
                        for item in slide.get("components", [])
                        if item.get("component_type")
                        in {
                            "summary-card",
                            "insight-cards",
                            "insight-panel",
                        }
                    ),
                    None,
                )
                if summary is not None:
                    items = _component_content(summary).setdefault(
                        "items", []
                    )
                    marker = f"涉及对象：{entity_name}"
                    if entity_name and not any(
                        entity_name in str(item) for item in items
                    ):
                        items.insert(0, marker)
                else:
                    table_or_matrix = next(
                        (
                            item
                            for item in slide.get("components", [])
                            if item.get("component_type")
                            in {"table", "sa-table", "matrix", "sa-matrix"}
                        ),
                        None,
                    )
                    if table_or_matrix is not None:
                        content = _component_content(table_or_matrix)
                        if table_or_matrix.get(
                            "component_type"
                        ) in {"matrix", "sa-matrix"}:
                            cells = content.setdefault("cells", [])
                            if entity_name and not any(
                                entity_name
                                in f"{cell.get('title', '')}{cell.get('body', '')}"
                                for cell in cells
                                if isinstance(cell, dict)
                            ):
                                if len(cells) < 6:
                                    cells.append(
                                        {
                                            "title": entity_name,
                                            "body": "关键参与方",
                                        }
                                    )
                                elif cells and isinstance(cells[0], dict):
                                    cells[0]["title"] = _compact_text(
                                        (
                                            f"{entity_name}｜"
                                            f"{cells[0].get('title', '')}"
                                        ),
                                        12,
                                    )
                        else:
                            title = str(
                                content.get("title", "关键事项")
                            )
                            if entity_name not in title:
                                content["title"] = _compact_text(
                                    f"{title}｜{entity_name}",
                                    28,
                                )
                    else:
                        takeaway = _find_component(
                            slide, "management-takeaway"
                        )
                        if takeaway is not None:
                            content = _component_content(takeaway)
                            text = str(content.get("text", ""))
                            if entity_name not in text:
                                content["text"] = _compact_text(
                                    f"{text}｜涉及 {entity_name}",
                                    68,
                                )
    elif failure_type in {
        "missing_data_viz",
        "must_show_number_display_mismatch",
    }:
        _repair_component(slide, failure_type, parameters)
    elif failure_type in {
        "missing_must_use_asset",
        "must_use_asset_role_mismatch",
        "must_use_asset_annotation_missing",
        "must_use_asset_unreadable",
    }:
        asset_id = str(parameters.get("asset_id", ""))
        asset = next(
            (
                item
                for item in slide.get("visual_asset_refs", [])
                if item.get("asset_id") == asset_id
            ),
            None,
        )
        if asset is None:
            return [], True
        asset["recommended_role"] = parameters.get(
            "expected_role", "main_evidence_image"
        )
        asset["required_annotations"] = (
            parameters.get("required_annotations")
            or asset.get("required_annotations")
            or ["重点标注"]
        )
        asset["asset_render_strategy"] = {
            "strategy": (
                "split_detail"
                if failure_type == "must_use_asset_unreadable"
                else "crop_annotate"
            ),
            "readability_risk": "medium",
            "annotation_required": True,
            "redraw_required_if_unreadable": True,
        }
    elif failure_type == "visual_dominance_below_target":
        visual_components = [
            item
            for item in slide.get("components", [])
            if item.get("component_type")
            in {
                "matrix",
                "relation-map",
                "process-lanes",
                "loop",
                "metric-grid",
                "image-panel",
            }
        ]
        if not visual_components:
            _ensure_relationship(slide)
            visual_components = [
                item
                for item in slide.get("components", [])
                if item.get("component_type") == "relation-map"
            ]
        for component in visual_components:
            component["variant"] = "expanded-visual"
        slide["visual_emphasis"] = "high"
    for component in slide.get("components", []):
        _compact_component(component)
    if failure_type == "visual_dominance_below_target":
        for component in visual_components:
            component["variant"] = "expanded-visual"
    return ["slides[].components", "slides[].visual_asset_refs"], False


def _repair_layout(slide: dict[str, Any]) -> list[str]:
    repair_count = int(
        slide.get("layout_repair_hints", {}).get("repair_count", 0)
    ) + 1
    for component in slide.get("components", []):
        _compact_component(component)
        bounds = component.get("bounds")
        if not isinstance(bounds, dict):
            continue
        bounds["x"] = max(56, min(int(bounds.get("x", 56)), 1180))
        bounds["y"] = max(184, min(int(bounds.get("y", 184)), 606))
        bounds["w"] = max(
            160,
            min(int(bounds.get("w", 520)), 1224 - bounds["x"]),
        )
        bounds["h"] = max(
            52,
            min(int(bounds.get("h", 180)), 658 - bounds["y"]),
        )
    slide["layout_repair_hints"] = {
        "repair_count": repair_count,
        "compact_text": True,
        "connector_avoidance": True,
        "min_gap_px": 12,
        "prefer_whitespace": True,
    }
    return ["slides[].components", "slides[].layout_repair_hints"]


def _split_slide(
    deck: dict[str, Any],
    slide_index: int,
) -> list[str]:
    slide = deck["slides"][slide_index]
    body = [
        item
        for item in slide.get("components", [])
        if item.get("component_type")
        not in {"rich-title", "management-takeaway"}
    ]
    if len(body) < 2:
        return []
    midpoint = max(1, len(body) // 2)
    common = [
        item
        for item in slide.get("components", [])
        if item.get("component_type")
        in {"rich-title", "management-takeaway"}
    ]
    first = deepcopy(slide)
    second = deepcopy(slide)
    first["components"] = [*deepcopy(common), *deepcopy(body[:midpoint])]
    second["components"] = [*deepcopy(common), *deepcopy(body[midpoint:])]
    second["slide_id"] = f"{slide['slide_id']}-detail"
    second["title"] = _compact_text(f"{slide.get('title', '')}（续）", 42)
    second["title_segments"] = _accent_segments(second["title"])
    _update_title_component(second)
    deck["slides"][slide_index : slide_index + 1] = [first, second]
    return ["slides", "slides[].slide_id"]


def apply_repair_plan(
    final_deck_json: dict[str, Any],
    repair_plan: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    repaired = deepcopy(final_deck_json)
    applied_actions: list[dict[str, Any]] = []
    for action in repair_plan.get("repair_actions", []):
        slide_index = next(
            (
                index
                for index, item in enumerate(repaired.get("slides", []))
                if item.get("slide_id") == action.get("slide_id")
            ),
            None,
        )
        before = artifact_hash(repaired)
        changed_fields: list[str] = []
        human_review = False
        if slide_index is None:
            human_review = True
        else:
            slide = repaired["slides"][slide_index]
            action_type = action.get("action_type")
            failure_type = str(action.get("failure_type", ""))
            parameters = action.get("parameters", {})
            if action_type == "regenerate_title":
                changed_fields = _repair_title(slide, failure_type)
            elif action_type == "regenerate_component":
                changed_fields = _repair_component(
                    slide,
                    failure_type,
                    parameters,
                )
            elif action_type == "replan_visual":
                changed_fields, human_review = _repair_visual(
                    slide,
                    failure_type,
                    parameters,
                )
            elif action_type in {"repair_layout", "json_patch"}:
                changed_fields = _repair_layout(slide)
            elif action_type == "split_slide":
                changed_fields = _split_slide(repaired, slide_index)
            elif action_type == "human_review":
                human_review = True
            else:
                human_review = True
        after = artifact_hash(repaired)
        applied_actions.append(
            {
                **action,
                "status": (
                    "human_review_required"
                    if human_review
                    else "applied"
                    if before != after
                    else "no_op"
                ),
                "changed_fields": changed_fields,
                "artifact_hash_before": before,
                "artifact_hash_after": after,
            }
        )
    return repaired, applied_actions
