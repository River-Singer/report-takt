from __future__ import annotations

import re
from typing import Any

from core.orchestration.semantic_classifier import (
    classify_slide_semantics,
)
from core.templates.page_patterns import PAGE_PATTERN_SPECS
from core.templates.registry import select_recipe


SLIDE_HEADING_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?"
    r"(?:(?:slide|page|p)\s*(?P<number_en>\d+)|"
    r"第\s*(?P<number_zh>\d+)\s*页)"
    r"\s*[|｜:：\-—]\s*(?P<title>.+?)\s*$",
    re.IGNORECASE,
)
APPENDIX_HEADING_RE = re.compile(r"^\s*附录\s*\d+", re.IGNORECASE)
SECTION_LABELS = {
    "正页内容",
    "页面结论",
    "初步结论",
    "关键观察",
    "当前建议",
    "关键动作",
    "双主线推进",
    "统一治理",
    "推荐口径",
    "公司人数基础",
    "E Line 人员参考",
    "首批覆盖建议",
    "准入条件",
    "回收机制",
    "推荐决策表述",
    "推荐组件",
    "页面主图",
    "汇报备注",
}
TABLE_HEADER_TERMS = {
    "平台",
    "建议定位",
    "核心场景",
    "管理策略",
    "指标",
    "数值",
    "事项",
    "建议",
    "风险",
    "影响",
    "方案",
    "描述",
    "优势",
    "综合判断",
    "时间",
    "工作重点",
    "关键交付",
    "决策项",
    "建议内容",
    "管理意义",
    "观察",
    "结论",
    "协同需求",
    "典型对象",
    "核心诉求",
    "更适合平台",
    "环节",
    "当前机制",
    "飞书价值",
    "能力模块",
    "典型功能",
    "对公司的价值",
    "主线",
    "定位",
    "关键任务",
    "治理机制",
    "作用",
    "条件",
    "判断标准",
    "触发条件",
    "处理方式",
}


def _clean_lines(text: str) -> list[str]:
    return [line.strip() for line in text.replace("\r\n", "\n").split("\n")]


def _slug(text: str) -> str:
    ascii_part = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return ascii_part[:40] or "slide"


def parse_structured_slides(text: str) -> list[dict[str, Any]]:
    lines = _clean_lines(text)
    headings: list[tuple[int, int, str]] = []
    for index, line in enumerate(lines):
        if line.count("|") >= 2 or line.count("｜") >= 2:
            continue
        match = SLIDE_HEADING_RE.match(line)
        if match:
            number = match.group("number_en") or match.group("number_zh")
            headings.append(
                (index, int(number), match.group("title").strip())
            )
    if not headings:
        return []

    slides: list[dict[str, Any]] = []
    for heading_index, (start, number, section_name) in enumerate(headings):
        end = headings[heading_index + 1][0] if heading_index + 1 < len(headings) else len(lines)
        block_lines = lines[start + 1 : end]
        appendix_at = next(
            (idx for idx, line in enumerate(block_lines) if APPENDIX_HEADING_RE.match(line)),
            None,
        )
        if appendix_at is not None:
            block_lines = block_lines[:appendix_at]
        nonempty = [line for line in block_lines if line]
        if not nonempty:
            continue
        title = nonempty[0]
        notes_at = next(
            (idx for idx, line in enumerate(nonempty) if line == "汇报备注"),
            None,
        )
        body_lines = nonempty[1 : notes_at] if notes_at is not None else nonempty[1:]
        speaker_notes = nonempty[notes_at + 1 :] if notes_at is not None else []
        slides.append(
            {
                "slide_number": number,
                "slide_id": f"slide-{number:02d}-{_slug(section_name)}",
                "section_name": section_name,
                "title": title,
                "body_lines": body_lines,
                "speaker_notes": speaker_notes,
                "source_ref": f"src-001-slide-{number:02d}",
            }
        )
    return slides


def _is_table_header(cells: list[str]) -> bool:
    return len(set(cells) & TABLE_HEADER_TERMS) >= 2


def _table_rows(lines: list[str]) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in lines:
        if "|" not in line:
            continue
        cells = [cell.strip() for cell in line.split("|") if cell.strip()]
        if len(cells) >= 2 and not _is_table_header(cells):
            rows.append(cells)
    return rows


def _content_lines(slide: dict[str, Any]) -> list[str]:
    result: list[str] = []
    skip_recommendations = False
    for line in slide["body_lines"]:
        if line == "推荐组件":
            skip_recommendations = True
            continue
        if skip_recommendations:
            continue
        if line in SECTION_LABELS or line.startswith(("使用用户提供", "可使用用户提供")):
            continue
        if line.startswith(("图中需要重点标注", "推荐组件")):
            continue
        if re.match(
            r"^(?:结论|事项|指标|项目)\s*[：:]\s*"
            r"(?:说明|描述|待补充|占位)$",
            line,
            flags=re.IGNORECASE,
        ):
            continue
        result.append(line)
    return result


def _short(text: str, limit: int = 92) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip(" -；;")
    return cleaned if len(cleaned) <= limit else f"{cleaned[: limit - 1]}…"


def _list_items(slide: dict[str, Any], limit: int = 6) -> list[str]:
    lines = _content_lines(slide)
    rows = _table_rows(lines)
    items = [
        _short("：".join(row[:3]))
        for row in rows
    ]
    if len(items) < limit:
        for line in lines:
            if "|" in line or len(line) < 5:
                continue
            cleaned = _short(line)
            if cleaned not in items:
                items.append(cleaned)
            if len(items) >= limit:
                break
    return items[:limit] or [_short(slide["title"])]


def _card_items(slide: dict[str, Any], limit: int = 6) -> list[dict[str, str]]:
    rows = _table_rows(_content_lines(slide))
    cards = [
        {"title": _short(row[0], 24), "body": _short("；".join(row[1:]), 110)}
        for row in rows[:limit]
    ]
    if len(cards) < limit:
        items = _list_items(slide, limit)
        for index, item in enumerate(items, start=1):
            if any(card["body"] == item for card in cards):
                continue
            cards.append({"title": f"要点 {index:02d}", "body": item})
            if len(cards) >= limit:
                break
    return cards[:limit]


def _number(value: str) -> float | None:
    match = re.search(r"(?<![A-Za-z])(\d[\d,]*(?:\.\d+)?)", value)
    if not match:
        return None
    number = float(match.group(1).replace(",", ""))
    if "万" in value and number > 1000:
        number /= 10000
    return round(number, 2)


def _chart_data(slide: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = []
    for row in _table_rows(_content_lines(slide)):
        values = [value for value in (_number(cell) for cell in row[1:]) if value is not None]
        if not values:
            continue
        data.append({"label": _short(row[0], 18), "value": values[-1]})
        if len(data) >= limit:
            break
    return data or [
        {"label": f"指标 {index:02d}", "value": value}
        for index, value in enumerate((100, 80, 60), start=1)
    ]


def _timeline_steps(slide: dict[str, Any], limit: int = 4) -> list[dict[str, str]]:
    rows = _table_rows(_content_lines(slide))
    steps = [
        {"label": _short(row[0], 20), "desc": _short("；".join(row[1:]), 90)}
        for row in rows[:limit]
    ]
    if not steps:
        steps = [
            {"label": f"阶段 {index:02d}", "desc": item}
            for index, item in enumerate(_list_items(slide, limit), start=1)
        ]
    return steps[:limit]


def _baseline_layout(role: str) -> str:
    return {
        "cover": "E01-COVER",
        "budget": "E08-BUDGET-BAR",
        "dataviz": "E09-DONUT-KPI",
        "roadmap": "E10-TIMELINE",
        "process": "E12-PROCESS",
        "risk": "E12-PROCESS",
        "evidence": "E13-ARCHITECTURE",
        "architecture": "E13-ARCHITECTURE",
        "decision": "E07-DECISION-MATRIX",
        "closing": "E03-EXEC-SUMMARY",
        "summary": "E03-EXEC-SUMMARY",
        "challenge": "E05-FIVE-CARDS",
    }.get(role, "E03-EXEC-SUMMARY")


def build_structured_blueprint(
    structured_slides: list[dict[str, Any]],
    template_package: dict[str, Any],
) -> dict[str, Any]:
    slides: list[dict[str, Any]] = []
    for structured in structured_slides:
        role, semantics, page_pattern, pattern_selection = (
            classify_slide_semantics(structured)
        )
        if (
            template_package["template_id"] == "swiss-theme"
            and page_pattern in PAGE_PATTERN_SPECS
        ):
            pattern_spec = PAGE_PATTERN_SPECS[page_pattern]
            layout_id = pattern_spec["layout_id"]
            recipe_id = pattern_spec["layout_id"]
            reason = (
                "Semantic primitives selected a universal B2B page pattern; "
                "Swiss contributes visual tokens only."
            )
            semantics = [
                *semantics,
                page_pattern,
                "management_takeaway",
            ]
        elif template_package["template_id"] == "baseline_default":
            layout_id = _baseline_layout(role)
            recipe_id = layout_id
            reason = "Structured source mapped to baseline registered layout."
        else:
            recipe = select_recipe(template_package, semantics, role)
            layout_id = recipe["recipe_id"]
            recipe_id = recipe["recipe_id"]
            reason = recipe.get("composition_rationale", "")
        slides.append(
            {
                **structured,
                "slide_role": role,
                "objective": structured["title"],
                "semantic_primitives": semantics,
                "page_pattern": page_pattern,
                "page_pattern_selection": pattern_selection,
                "template_layout_id": layout_id,
                "recipe_id": recipe_id,
                "layout_selection_reason": reason,
            }
        )
    return {
        "schema_version": "1.0.0",
        "deck_id": "deck-structured-source",
        "narrative": structured_slides[0]["title"],
        "authoring_mode": "structured_source",
        "expected_slide_count": len(structured_slides),
        "template_id": template_package["template_id"],
        "layout_family": template_package["layout_family"],
        "slides": slides,
    }


def _takeaway(slide: dict[str, Any]) -> str:
    labels = {
        "页面结论",
        "初步结论",
        "推荐决策表述",
        "管理层建议",
    }
    lines = slide.get("body_lines", [])
    for index, line in enumerate(lines):
        if line in labels and index + 1 < len(lines):
            candidate = lines[index + 1]
            if candidate and candidate not in SECTION_LABELS:
                takeaway = _short(candidate, 78)
                if _normalized_text(takeaway) != _normalized_text(
                    slide.get("title", "")
                ):
                    return takeaway
    title = _short(
        slide.get("objective") or slide.get("title", ""), 78
    )
    rows = _table_rows(_content_lines(slide))
    for row in rows:
        alternative = _short("：".join(row[:3]), 78)
        if _normalized_text(alternative) != _normalized_text(title):
            return alternative
    return title


def _normalized_text(value: Any) -> str:
    return re.sub(
        r"[\s，。、“”‘’：:；;（）()【】\[\]]+",
        "",
        str(value),
    ).lower()


def _rows(slide: dict[str, Any], limit: int = 8) -> list[list[str]]:
    return _table_rows(_content_lines(slide))[:limit]


def _headers_for_rows(rows: list[list[str]]) -> list[str]:
    width = max((len(row) for row in rows), default=2)
    defaults = ["事项", "说明", "建议", "管理意义", "备注", "状态"]
    return defaults[:width]


def _matrix_cells(slide: dict[str, Any], limit: int = 6) -> list[dict[str, str]]:
    rows = _rows(slide, limit)
    if rows:
        return [
            {
                "title": _short(row[0], 18),
                "body": _short("；".join(row[1:]), 64),
            }
            for row in rows
        ]
    return _card_items(slide, limit)


def _metrics(slide: dict[str, Any], limit: int = 6) -> list[dict[str, str]]:
    metrics: list[dict[str, str]] = []
    for row in _rows(slide, 16):
        joined = " ".join(row[1:])
        match = re.search(
            r"\d[\d,.]*(?:\s*(?:%|人|分|篇|条|万|元|RMB|年))?",
            joined,
        )
        if match:
            metrics.append(
                {
                    "label": _short(row[0], 16),
                    "value": match.group(0).strip(),
                }
            )
        if len(metrics) >= limit:
            break
    return metrics


def _asset_for_slide(
    slide_id: str,
    visualization_plan: dict[str, Any] | None,
    source_assets: dict[str, Any] | None,
) -> dict[str, Any] | None:
    plan = visualization_plan or {}
    wanted = [
        item["asset_id"]
        for item in plan.get("must_use_assets", [])
        if item.get("asset_id")
    ]
    assets = {
        item.get("asset_id"): item
        for item in (source_assets or {}).get("images", [])
    }
    candidates = [assets[asset_id] for asset_id in wanted if asset_id in assets]
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda item: int(item.get("pixel_width", 0))
        * int(item.get("pixel_height", 0)),
    )


def _component(
    component_id: str,
    component_type: str,
    bounds: tuple[int, int, int, int],
    content: dict[str, Any],
) -> dict[str, Any]:
    x, y, w, h = bounds
    return {
        "component_id": component_id,
        "component_type": component_type,
        "component_role": component_type,
        "bounds": {"x": x, "y": y, "w": w, "h": h},
        "content": content,
        "pptx_compatible": True,
    }


def _component_variant(
    component_type: str,
    page_pattern: str | None,
    content: dict[str, Any],
) -> str:
    if component_type == "metric-grid":
        return (
            "compact-kpi-card"
            if len(content.get("metrics", [])) > 4
            else "dashboard-tile"
        )
    if component_type in {"insight-cards", "insight-panel"}:
        if page_pattern == "risk-control-matrix":
            return "risk-warning-card"
        if page_pattern in {
            "decision-request-board",
            "budget-decision-table",
        }:
            return "recommendation-card"
        return "left-blue-rule"
    if component_type == "summary-card":
        return (
            "recommendation-card"
            if page_pattern
            in {
                "budget-decision-table",
                "decision-request-board",
                "platform-value-composite",
            }
            else "soft-callout-card"
        )
    if component_type == "management-takeaway":
        return "decision-strip"
    if component_type == "matrix":
        return "comparison-matrix"
    if component_type == "image-panel":
        return "evidence-panel"
    if component_type in {"relation-map", "loop", "process-lanes"}:
        return "native-topology"
    return "default"


def _apply_component_variants(
    components: list[dict[str, Any]],
    page_pattern: str | None,
) -> None:
    for component in components:
        component_type = str(component.get("component_type", ""))
        content = component.get("content")
        if not isinstance(content, dict):
            content = component
        component.setdefault(
            "variant",
            _component_variant(component_type, page_pattern, content),
        )


def _b2b_components(
    slide: dict[str, Any],
    visualization_plan: dict[str, Any] | None,
    source_assets: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    pattern = slide.get("page_pattern")
    title = {
        "component_id": "cmp-title",
        "component_type": "rich-title",
        "title": slide["title"],
        "title_segments": slide.get("title_segments", []),
        "content": {
            "title": slide["title"],
            "segments": slide.get("title_segments", []),
        },
    }
    takeaway = _component(
        "cmp-takeaway",
        "management-takeaway",
        (56, 606, 1168, 52),
        {"text": _takeaway(slide)},
    )
    rows = _rows(slide, 8)
    table_content = {
        "title": slide.get("section_name", "关键事项"),
        "headers": _headers_for_rows(rows),
        "rows": rows,
    }
    matrix_content = {
        "title": slide.get("section_name", "核心结构"),
        "cells": _matrix_cells(slide),
    }
    insight_content = {
        "title": "管理洞察",
        "items": _list_items(slide, 4),
    }
    asset = _asset_for_slide(
        slide["slide_id"], visualization_plan, source_assets
    )
    image_content = {
        "asset_id": asset.get("asset_id") if asset else "",
        "caption": "用户提供的主证据图" if asset else "主证据图待补充",
        "fit": "contain",
    }
    metrics_content = {
        "title": "关键数据",
        "metrics": _metrics(slide),
    }
    relation_content = {
        "title": "关系与闭环",
        "nodes": [
            {"label": _short(row[0], 18)}
            for row in _rows(slide, 6)
        ],
    }
    if not relation_content["nodes"]:
        relation_content["nodes"] = [
            {"label": _short(item, 18)}
            for item in _list_items(slide, 6)
        ]
    timeline_content = {
        "title": "推进路径",
        "steps": _timeline_steps(slide, 4),
    }
    badges = [
        item
        for item in ("企业微信", "飞书", "钉钉", "Teams", "WPS")
        if item in " ".join(slide.get("body_lines", []))
    ]

    if pattern == "industry-network-overview":
        return [
            title,
            _component(
                "cmp-legend", "badge-row", (56, 184, 1168, 34),
                {"items": badges or ["企业微信", "飞书", "钉钉", "Teams"]},
            ),
            _component(
                "cmp-main-image", "image-panel", (56, 230, 820, 356),
                image_content,
            ),
            _component(
                "cmp-insights", "insight-cards", (900, 230, 324, 356),
                insight_content,
            ),
            takeaway,
        ]
    if pattern == "trial-data-dashboard":
        return [
            title,
            _component(
                "cmp-main-image", "image-panel", (56, 184, 744, 402),
                image_content,
            ),
            _component(
                "cmp-metrics", "metric-grid", (824, 184, 400, 190),
                metrics_content,
            ),
            _component(
                "cmp-insights", "insight-cards", (824, 390, 400, 196),
                insight_content,
            ),
            takeaway,
        ]
    if pattern == "jira-feishu-collaboration-flow":
        return [
            title,
            _component(
                "cmp-main-image", "image-panel", (56, 184, 744, 402),
                image_content,
            ),
            _component(
                "cmp-relation", "relation-map", (824, 184, 400, 210),
                relation_content,
            ),
            _component(
                "cmp-risks", "insight-cards", (824, 410, 400, 176),
                insight_content,
            ),
            takeaway,
        ]
    if pattern == "dual-panel-foundation":
        return [
            title,
            _component(
                "cmp-main-image", "image-panel", (56, 184, 736, 330),
                image_content,
            ),
            _component(
                "cmp-positioning", "matrix", (816, 184, 408, 330),
                matrix_content,
            ),
            _component(
                "cmp-security", "summary-card", (56, 530, 1168, 56),
                {"title": "边界与治理", "items": _list_items(slide, 3)},
            ),
            takeaway,
        ]
    if pattern == "dual-track-migration-roadmap":
        return [
            title,
            _component(
                "cmp-lanes", "process-lanes", (56, 184, 820, 402),
                {
                    "title": "双轨推进",
                    "tracks": [
                        {
                            "label": "Track 1｜企业微信固基",
                            "items": ["基础连接", "轻 OA", "客户/经销商协同"],
                        },
                        {
                            "label": "Track 2｜飞书增效",
                            "items": ["研发协同", "项目管理", "知识与 AI"],
                        },
                    ],
                    "milestones": ["HR 主数据", "ITSM 申请", "IDP/应用迁移"],
                },
            ),
            _component(
                "cmp-governance", "insight-cards", (900, 184, 324, 402),
                insight_content,
            ),
            takeaway,
        ]
    if pattern == "platform-value-composite":
        return [
            title,
            _component(
                "cmp-relation", "relation-map", (56, 184, 520, 188),
                relation_content,
            ),
            _component(
                "cmp-evidence", "image-panel", (600, 184, 624, 188),
                image_content,
            ),
            _component(
                "cmp-matrix", "matrix", (56, 388, 760, 198),
                matrix_content,
            ),
            _component(
                "cmp-budget", "summary-card", (840, 388, 384, 198),
                {"title": "预算与推广", "items": _list_items(slide, 5)},
            ),
            takeaway,
        ]
    if pattern in {
        "executive-summary-card-grid",
        "scenario-segmentation-matrix",
        "three-option-decision-comparison",
    }:
        return [
            title,
            _component(
                "cmp-matrix", "matrix", (56, 184, 1168, 402),
                matrix_content,
            ),
            takeaway,
        ]
    if pattern == "budget-decision-table":
        return [
            title,
            _component(
                "cmp-budget-table", "table", (56, 184, 780, 402),
                table_content,
            ),
            _component(
                "cmp-recommendation", "summary-card", (860, 184, 364, 402),
                {"title": "推荐采购口径", "items": _list_items(slide, 5)},
            ),
            takeaway,
        ]
    if pattern == "coverage-rationale-funnel":
        return [
            title,
            _component(
                "cmp-funnel", "funnel", (56, 184, 430, 402),
                {
                    "title": "3,000 账号覆盖逻辑",
                    "metrics": _metrics(slide, 5),
                },
            ),
            _component(
                "cmp-coverage-table", "table", (510, 184, 714, 402),
                table_content,
            ),
            takeaway,
        ]
    if pattern == "budget-strategy-panel":
        return [
            title,
            _component(
                "cmp-metrics", "metric-grid", (56, 184, 1168, 142),
                metrics_content,
            ),
            _component(
                "cmp-strategy", "matrix", (56, 344, 1168, 242),
                matrix_content,
            ),
            takeaway,
        ]
    if pattern == "account-governance-loop":
        return [
            title,
            _component(
                "cmp-criteria", "matrix", (56, 184, 560, 402),
                matrix_content,
            ),
            _component(
                "cmp-loop", "loop", (640, 184, 584, 402),
                {
                    "title": "申请—使用—评估—回收",
                    "steps": ["申请准入", "场景使用", "活跃复盘", "动态回收"],
                },
            ),
            takeaway,
        ]
    if pattern == "risk-control-matrix":
        return [
            title,
            _component(
                "cmp-risk-table", "table", (56, 184, 820, 402),
                table_content,
            ),
            _component(
                "cmp-loop", "loop", (900, 184, 324, 402),
                {
                    "title": "治理闭环",
                    "steps": ["定边界", "发 SOP", "看活跃", "再调整"],
                },
            ),
            takeaway,
        ]
    if pattern == "timeline-progress-enablement":
        deliverable_rows = _rows(slide, 5)
        return [
            title,
            _component(
                "cmp-timeline", "timeline", (56, 184, 820, 402),
                timeline_content,
            ),
            _component(
                "cmp-deliverables", "summary-card", (900, 184, 324, 402),
                {
                    "title": "阶段交付",
                    "items": (
                        [
                            _short(row[-1], 30)
                            for row in deliverable_rows
                            if row
                        ]
                        or _list_items(slide, 5)
                    ),
                },
            ),
            takeaway,
        ]
    if pattern == "decision-request-board":
        return [
            title,
            _component(
                "cmp-decision-table", "table", (56, 184, 760, 402),
                table_content,
            ),
            _component(
                "cmp-actions", "timeline", (840, 184, 384, 402),
                {
                    "title": "批准后动作",
                    "steps": [
                        {"label": "30 天", "desc": "定范围、定预算、定 SOP"},
                        {"label": "90 天", "desc": "跑通关键场景并复盘"},
                        {"label": "180 天", "desc": "评估扩容与机制固化"},
                    ],
                },
            ),
            takeaway,
        ]
    if pattern == "executive-closing-architecture":
        return [
            title,
            _component(
                "cmp-architecture", "relation-map", (56, 184, 760, 402),
                relation_content,
            ),
            _component(
                "cmp-conclusions", "insight-cards", (840, 184, 384, 402),
                insight_content,
            ),
            takeaway,
        ]
    return [
        title,
        _component(
            "cmp-matrix", "matrix", (56, 184, 1168, 402),
            matrix_content,
        ),
        takeaway,
    ]


def _swiss_components(slide: dict[str, Any]) -> list[dict[str, Any]]:
    layout = slide["recipe_id"]
    heading = slide["title"]
    title = {
        "component_id": "cmp-title",
        "component_type": "rich-title",
        "title": heading,
        "title_segments": slide.get("title_segments", []),
        "accent_terms": [
            item["text"]
            for item in slide.get("title_segments", [])
            if item.get("style") == "title-accent"
        ],
    }
    if layout == "SW02":
        return [
            title,
            {
                "component_id": "cmp-timeline",
                "component_type": "sa-timeline",
                "title": "推进路径",
                "steps": _timeline_steps(slide),
            },
            {
                "component_id": "cmp-summary",
                "component_type": "summary-card",
                "title": "管理要点",
                "items": _list_items(slide, 4),
            },
        ]
    if layout == "SW07":
        return [
            title,
            {
                "component_id": "cmp-chart",
                "component_type": "dv-bar",
                "title": heading,
                "unit": "内部材料口径",
                "source_ref": slide["source_ref"],
                "data": _chart_data(slide),
            },
            {
                "component_id": "cmp-insight",
                "component_type": "insight-panel",
                "title": "管理启示",
                "items": _list_items(slide, 3),
            },
            {
                "component_id": "cmp-source",
                "component_type": "source-note",
                "text": f"来源：{slide['source_ref']}",
            },
        ]
    if layout == "SW17":
        items = _list_items(slide, 8)
        nodes = [{"label": item[:20]} for item in items[:5]]
        while len(nodes) < 5:
            nodes.append({"label": f"协同节点 {len(nodes) + 1}"})
        explanations = items[5:8] or items[:3]
        while len(explanations) < 3:
            explanations.append(
                f"围绕{slide['section_name']}明确边界、责任与闭环。"
            )
        return [
            title,
            {
                "component_id": "cmp-relation",
                "component_type": "sa-relation",
                "nodes": nodes,
            },
            {
                "component_id": "cmp-explanation",
                "component_type": "three-column-explanation",
                "items": explanations,
            },
        ]
    return [
        title,
        {
            "component_id": "cmp-list",
            "component_type": "sa-list",
            "title": slide["section_name"],
            "items": (
                _card_items(slide)
                if layout in {"SW04", "SW16", "SW19"}
                else _list_items(slide, 6)
            ),
        },
    ]


def build_structured_components(
    deck_blueprint: dict[str, Any],
    template_package: dict[str, Any],
    *,
    page_visualization_plans: dict[str, Any] | None = None,
    source_assets: dict[str, Any] | None = None,
) -> dict[str, Any]:
    slides: list[dict[str, Any]] = []
    plans_by_slide = {
        item["slide_id"]: item
        for item in (page_visualization_plans or {}).get("slides", [])
    }
    recipe_map = {
        item["recipe_id"]: item
        for item in template_package.get("topology_recipes", [])
    }
    for slide in deck_blueprint["slides"]:
        if (
            template_package["template_id"] == "swiss-theme"
            and str(slide.get("recipe_id", "")).startswith("B2B")
        ):
            components = _b2b_components(
                slide,
                plans_by_slide.get(slide["slide_id"]),
                source_assets,
            )
        elif template_package["template_id"] == "swiss-theme":
            components = _swiss_components(slide)
        else:
            recipe = recipe_map.get(slide["recipe_id"], {})
            component_types = recipe.get("component_mix") or ["sa-list"]
            components = []
            for index, component_type in enumerate(component_types, start=1):
                if component_type == "rich-title":
                    components.append(
                        {
                            "component_id": f"cmp-{index}",
                            "component_type": "rich-title",
                            "content": {"title": slide["title"]},
                        }
                    )
                else:
                    components.append(
                        {
                            "component_id": f"cmp-{index}",
                            "component_type": component_type,
                            "content": {
                                "title": slide["section_name"],
                                "items": _list_items(slide, 6),
                            },
                        }
                    )
        _apply_component_variants(
            components,
            slide.get("page_pattern"),
        )
        slides.append(
            {
                "schema_version": "1.0.0",
                "slide_id": slide["slide_id"],
                "title": slide["title"],
                "template_layout_id": slide["template_layout_id"],
                "recipe_id": slide["recipe_id"],
                "page_pattern": slide.get("page_pattern"),
                "components": components,
            }
        )
    return {
        "schema_version": "1.0.0",
        "deck_id": deck_blueprint["deck_id"],
        "template_id": template_package["template_id"],
        "slides": slides,
    }
