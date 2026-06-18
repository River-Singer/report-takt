from __future__ import annotations

import re
from typing import Any

from core.orchestration.structured_slide_authoring import (
    build_structured_blueprint,
    build_structured_components,
    parse_structured_slides,
)
from core.templates.registry import select_recipe


def _sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[。!?])\s*|(?<=[.!?])\s+", cleaned)
    return [p.strip(" -") for p in parts if len(p.strip()) > 8]


def _bullet_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("-", "1.", "2.", "3.", "4.", "5.")):
            lines.append(stripped.strip("- 1234567890.、"))
    return [line for line in lines if len(line) > 4]


def _budget_figures(text: str) -> list[dict[str, Any]]:
    figure_specs = [
        ("飞书最低预算", r"最低\s*1,?419,?000|1,419,000", 141.9),
        ("飞书最高预算", r"最高\s*3,?790,?000|3,790,000", 379.0),
        ("企微高级服务", r"1,?059,?700", 106.0),
        ("会议服务", r"50,?000", 5.0),
    ]
    figures = []
    for label, pattern, value in figure_specs:
        if re.search(pattern, text):
            figures.append({"label": label, "value": value})
    return figures


def _signals(text: str) -> dict[str, Any]:
    return {
        "mentions_feishu": "飞书" in text,
        "mentions_wecom": "企微" in text or "企业微信" in text,
        "mentions_teams": "Teams" in text,
        "mentions_budget": any(term in text for term in ["预算", "成本", "RMB"]),
        "budget_figures": _budget_figures(text),
    }


def build_content_ir(source: dict[str, Any]) -> dict[str, Any]:
    text = str(source["text"])
    structured_slides = parse_structured_slides(text)
    points = _bullet_lines(text)
    if len(points) < 8:
        points.extend(_sentences(text)[: 8 - len(points)])
    return {
        "schema_version": "1.0.0",
        "content_id": f"content-{source['source_id']}",
        "source_summary": _sentences(text)[0] if _sentences(text) else str(source["title"]),
        "key_points": points[:10],
        "signals": _signals(text),
        "authoring_mode": (
            "structured_source" if structured_slides else "deterministic_summary"
        ),
        "structured_slides": structured_slides,
        "expected_slide_count": (
            len(structured_slides) if structured_slides else None
        ),
        "source_refs": [
            {
                "source_ref": "src-001",
                "source_name": source["source_name"],
                "quote": str(source["title"]),
            }
        ],
    }


def build_evidence_map(source: dict[str, Any], content_ir: dict[str, Any]) -> dict[str, Any]:
    structured_slides = content_ir.get("structured_slides", [])
    if structured_slides:
        return {
            "schema_version": "1.0.0",
            "evidence": [
                {
                    "source_ref": slide["source_ref"],
                    "source_name": source["source_name"],
                    "evidence_type": "document_section",
                    "summary": slide["title"],
                    "slide_id": slide["slide_id"],
                }
                for slide in structured_slides
            ],
        }
    return {
        "schema_version": "1.0.0",
        "evidence": [
            {
                "source_ref": "src-001",
                "source_name": source["source_name"],
                "evidence_type": "document",
                "summary": content_ir["source_summary"],
            }
        ],
    }


def build_deck_blueprint(content_ir: dict[str, Any], template_package: dict[str, Any]) -> dict[str, Any]:
    structured_slides = content_ir.get("structured_slides", [])
    if structured_slides:
        return build_structured_blueprint(
            structured_slides,
            template_package,
        )
    collaboration_case = content_ir.get("signals", {}).get("mentions_feishu") and content_ir.get("signals", {}).get("mentions_wecom")
    if collaboration_case:
        narrative = "先明确多协同工具定位，再把引进步骤、成本控制和安全管控转成可执行方案。"
        titles = {
            "business_challenge_5col": "企微、飞书、Teams 并行协同需要处理五类落地约束",
            "method_to_implementation": "以工具定位和成本边界牵引并行协同分阶段落地",
            "dataviz_insight_page": "预算测算应支撑账号额度、服务范围和推广节奏决策",
        }
    else:
        narrative = "先识别挑战与约束，再把方法论转成实施路径，最后用数据化指标说明推进重点。"
        titles = {
            "business_challenge_5col": "AI 协同办公落地需要同步处理五类关键挑战",
            "method_to_implementation": "以方法论评估牵引 AI 协同办公分阶段落地",
            "dataviz_insight_page": "规模推广前应先用阶段指标验证价值与风险",
        }
    slide_specs = [
        {
            "slide_id": "business_challenge_5col",
            "slide_role": "challenge",
            "objective": "概括 AI 协同办公落地的五类关键挑战",
            "title": titles["business_challenge_5col"],
            "semantic_primitives": ["parallel_challenges", "business_domain_portfolio"],
            "baseline_layout_id": "E05-FIVE-CARDS",
        },
        {
            "slide_id": "method_to_implementation",
            "slide_role": "implementation",
            "objective": "解释 AI 协同办公从评估方法到落地路径的转换",
            "title": titles["method_to_implementation"],
            "semantic_primitives": ["time", "process", "metric", "implementation_path"],
            "baseline_layout_id": "E06-METHOD-PATH",
        },
        {
            "slide_id": "dataviz_insight_page",
            "slide_role": "budget",
            "objective": "用阶段化指标说明资源投入和推广节奏",
            "title": titles["dataviz_insight_page"],
            "semantic_primitives": ["data_storytelling", "ranking", "budget", "insight_panel"],
            "baseline_layout_id": "E08-BUDGET-BAR",
        },
    ]
    slides = []
    for spec in slide_specs:
        if template_package["template_id"] == "baseline_default":
            layout_id = spec["baseline_layout_id"]
            recipe_id = layout_id
            selection_reason = "Baseline deterministic compatibility mapping."
        else:
            recipe = select_recipe(
                template_package,
                spec["semantic_primitives"],
                spec["slide_role"],
            )
            layout_id = recipe["recipe_id"]
            recipe_id = recipe["recipe_id"]
            selection_reason = recipe.get("composition_rationale", "")
        slides.append({
            key: value
            for key, value in spec.items()
            if key != "baseline_layout_id"
        } | {
            "template_layout_id": layout_id,
            "recipe_id": recipe_id,
            "layout_selection_reason": selection_reason,
        })
    return {
        "schema_version": "1.0.0",
        "deck_id": "deck-ai-collaboration-roadmap",
        "narrative": narrative,
        "template_id": template_package["template_id"],
        "layout_family": template_package["layout_family"],
        "slides": slides,
    }


def build_slide_intent_ir(deck_blueprint: dict[str, Any], template_package: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "template_id": template_package["template_id"],
        "slides": [
            {
                "schema_version": "1.0.0",
                "slide_id": slide["slide_id"],
                "slide_role": slide["slide_role"],
                "template_layout_id": slide.get("template_layout_id", ""),
                "recipe_id": slide.get("recipe_id", slide.get("template_layout_id", "")),
                "title": slide["title"],
                "original_title": slide.get(
                    "original_title", slide["title"]
                ),
                "title_segments": slide.get("title_segments", []),
                "title_type": slide.get("title_type", "assertion"),
                "title_problem_diagnosis": slide.get(
                    "title_problem_diagnosis", {}
                ),
                "semantic_primitives": slide["semantic_primitives"],
                "page_pattern": slide.get("page_pattern"),
                "audience": "management",
            }
            for slide in deck_blueprint["slides"]
        ],
    }


def build_slide_composition_ir(
    slide_intent_ir: dict[str, Any],
    template_package: dict[str, Any],
) -> dict[str, Any]:
    zone_map = {
        "business_challenge_5col": [
            {"zone_id": "z-title", "component_type": "rich-title"},
            {"zone_id": "z-cards", "component_type": "sa-list"},
        ],
        "method_to_implementation": [
            {"zone_id": "z-title", "component_type": "rich-title"},
            {"zone_id": "z-source", "component_type": "source-band"},
            {"zone_id": "z-left", "component_type": "checklist"},
            {"zone_id": "z-flow", "component_type": "dv-arrow"},
            {"zone_id": "z-right", "component_type": "sa-matrix"},
            {"zone_id": "z-bottom", "component_type": "conclusion-bar"},
        ],
        "dataviz_insight_page": [
            {"zone_id": "z-title", "component_type": "rich-title"},
            {"zone_id": "z-chart", "component_type": "dv-bar"},
            {"zone_id": "z-insight", "component_type": "insight-panel"},
            {"zone_id": "z-source", "component_type": "source-note"},
        ],
    }
    connector_map = {
        "method_to_implementation": [{"from": "z-left", "to": "z-right", "connector_type": "arrow"}]
    }
    recipe_map = {item["recipe_id"]: item for item in template_package["topology_recipes"]}
    slides = []
    for slide in slide_intent_ir["slides"]:
        if (
            template_package["template_id"] == "baseline_default"
            and slide["slide_id"] in zone_map
        ):
            zones = zone_map[slide["slide_id"]]
            connectors = connector_map.get(slide["slide_id"], [])
        else:
            recipe = recipe_map[slide["recipe_id"]]
            zones = [
                {"zone_id": f"z-{idx}", "component_type": component_type}
                for idx, component_type in enumerate(recipe.get("component_mix", []), start=1)
            ]
            if "sa-relation" in recipe.get("component_mix", []):
                connectors = [
                    {
                        "from": "relation-node-1",
                        "to": "relation-node-3",
                        "connector_type": "orthogonal_arrow",
                    },
                    {
                        "from": "relation-node-2",
                        "to": "relation-node-3",
                        "connector_type": "orthogonal_arrow",
                    },
                    {
                        "from": "relation-node-3",
                        "to": "relation-node-4",
                        "connector_type": "orthogonal_arrow",
                    },
                    {
                        "from": "relation-node-3",
                        "to": "relation-node-5",
                        "connector_type": "orthogonal_arrow",
                    },
                ]
            else:
                connectors = []
        slides.append({
            "schema_version": "1.0.0",
            "slide_id": slide["slide_id"],
            "template_layout_id": slide.get("template_layout_id", ""),
            "recipe_id": slide.get("recipe_id", ""),
            "zones": zones,
            "connectors": connectors,
        })
    return {
        "schema_version": "1.0.0",
        "template_id": template_package["template_id"],
        "slides": slides,
    }


def _source_text(evidence_map: dict[str, Any]) -> str:
    evidence = evidence_map["evidence"][0]
    return f"{evidence['source_name']} / {evidence['summary'][:36]}"


def _challenge_cards(content_ir: dict[str, Any]) -> list[dict[str, str]]:
    points = content_ir["key_points"]
    signals = content_ir.get("signals", {})
    if signals.get("mentions_feishu") and signals.get("mentions_wecom"):
        defaults = [
            ("工具定位", "Teams 面向涉外协同，企微承接微信生态，飞书聚焦研发、项目和 AI 协作。"),
            ("使用边界", "国内外协同、员工/经销商/客户、研发专业团队需要分层匹配工具。"),
            ("成本控制", "飞书账号建议定额申请，企微高级能力按 C 岗和专业人员覆盖。"),
            ("安全管控", "增购后需同步配置数据安全、权限边界和内部管控能力。"),
            ("推广机制", "需要协同软件使用规范、配套场景 SOP 和持续运营支持。"),
        ]
        return [{"title": title, "body": body} for title, body in defaults]
    else:
        defaults = [
            ("场景选择", "优先识别高价值、高就绪度场景，避免泛化铺开。"),
            ("流程嵌入", "把 AI 输出接入审批、知识库和项目管理流程。"),
            ("组织机制", "形成治理牵引和一线创新并行的推进机制。"),
            ("数据安全", "在推广前明确权限边界、数据口径和合规要求。"),
            ("持续运营", "用指标看板、培训和复盘机制保障规模化效果。"),
        ]
    cards = []
    for idx, (title, body) in enumerate(defaults):
        cards.append({"title": title, "body": points[idx] if idx < len(points) else body})
    return cards


def _method_checklist(content_ir: dict[str, Any]) -> list[str]:
    signals = content_ir.get("signals", {})
    if signals.get("mentions_feishu") and signals.get("mentions_wecom"):
        return [
            "明确 Teams、企微、飞书三类工具的定位和使用边界。",
            "飞书企业版按研发、产品、销售、信息、人事等专业部门刚需定额申请。",
            "员工企微保留基础覆盖，并补充高级协同与安全服务能力。",
            "企微应用与飞书应用按刚需迁移或保持一致，避免重复建设。",
            "将使用规范、配套场景 SOP、导入服务和系统对接纳入同一推进计划。",
        ]
    return content_ir["key_points"][:5]


def build_component_ir(
    slide_intent_ir: dict[str, Any],
    slide_composition_ir: dict[str, Any],
    content_ir: dict[str, Any],
    evidence_map: dict[str, Any],
    template_package: dict[str, Any],
    page_visualization_plans: dict[str, Any] | None = None,
    source_assets: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if content_ir.get("structured_slides"):
        return build_structured_components(
            {
                "schema_version": "1.0.0",
                "deck_id": "deck-structured-source",
                "slides": [
                    {
                        **next(
                            item
                            for item in content_ir["structured_slides"]
                            if item["slide_id"] == slide["slide_id"]
                        ),
                        **slide,
                    }
                    for slide in slide_intent_ir["slides"]
                ],
            },
            template_package,
            page_visualization_plans=page_visualization_plans,
            source_assets=source_assets,
        )
    points = content_ir["key_points"]
    signals = content_ir.get("signals", {})
    collaboration_case = signals.get("mentions_feishu") and signals.get("mentions_wecom")
    method_title = (
        "以工具定位和成本边界牵引并行协同分阶段落地"
        if collaboration_case
        else "以方法论评估牵引 AI 协同办公分阶段落地"
    )
    challenge_title = (
        "企微、飞书、Teams 并行协同需要处理五类落地约束"
        if collaboration_case
        else "AI 协同办公落地需要同步处理五类关键挑战"
    )
    dataviz_title = (
        "预算测算应支撑账号额度、服务范围和推广节奏决策"
        if collaboration_case
        else "规模推广前应先用阶段指标验证价值与风险"
    )
    chart_data = signals.get("budget_figures") or [
        {"label": "场景识别", "value": 62},
        {"label": "POC验证", "value": 78},
        {"label": "流程嵌入", "value": 86},
        {"label": "规模推广", "value": 72},
    ]
    chart_title = (
        "飞书账号与企微高级服务构成年度预算测算的主要支出"
        if signals.get("budget_figures")
        else "四阶段推进重点呈现由低风险验证到规模运营的递进关系"
    )
    chart_unit = "万元 RMB / 年" if signals.get("budget_figures") else "综合优先级指数"
    stages = [
        ("定位分层", "明确 Teams、企微、飞书在涉外、微信生态和研发协同中的边界"),
        ("账号申请", "飞书按需定额申请，企微高级能力优先覆盖 C 岗及专业人员"),
        ("系统对接", "梳理企微服务应用，按刚需迁移或保持两边一致性"),
        ("规范推广", "形成协同软件使用规范、场景 SOP 和成本管控机制"),
    ]
    slide_components = {
        "business_challenge_5col": [
            {
                "component_id": "cmp-title",
                "component_type": "rich-title",
                "title": challenge_title,
                "accent_terms": ["五类落地约束"] if collaboration_case else ["五类关键挑战"],
            },
            {
                "component_id": "cmp-challenge-cards",
                "component_type": "sa-list",
                "items": _challenge_cards(content_ir),
            },
        ],
        "method_to_implementation": [
            {
                "component_id": "cmp-title",
                "component_type": "rich-title",
                "title": method_title,
                "accent_terms": ["工具定位", "成本边界"] if collaboration_case else ["方法论评估", "分阶段落地"],
            },
            {
                "component_id": "cmp-source",
                "component_type": "source-band",
                "label": "来源依据",
                "text": "协同办公一体化方案 / 人员规模与预算测算 / 企微飞书并行引进步骤",
                "source_ref": evidence_map["evidence"][0]["source_ref"],
            },
            {
                "component_id": "cmp-checklist",
                "component_type": "checklist",
                "title": "方案落地关注点" if collaboration_case else "方法论评估关注点",
                "items": _method_checklist(content_ir),
            },
            {"component_id": "cmp-arrow", "component_type": "dv-arrow", "label": "转化为实施路径"},
            {
                "component_id": "cmp-matrix",
                "component_type": "sa-matrix",
                "title": "四阶段实施矩阵",
                "cells": [{"title": title, "body": body} for title, body in stages],
            },
            {
                "component_id": "cmp-conclusion",
                "component_type": "conclusion-bar",
                "text": "建议采用 Teams 涉外、企微生态连接、飞书专业协同的并行路径，并以账号额度和安全管控约束成本。",
            },
        ],
        "dataviz_insight_page": [
            {
                "component_id": "cmp-title",
                "component_type": "rich-title",
                "title": dataviz_title,
                "accent_terms": ["预算测算", "账号额度"] if collaboration_case else ["阶段指标", "价值与风险"],
            },
            {
                "component_id": "cmp-chart",
                "component_type": "dv-bar",
                "title": chart_title,
                "unit": chart_unit,
                "source_ref": evidence_map["evidence"][0]["source_ref"],
                "data": chart_data,
            },
            {
                "component_id": "cmp-insight",
                "component_type": "insight-panel",
                "title": "管理启示",
                "items": [
                    "飞书企业版应按专业部门刚需定额申请，避免一次性全量铺开。",
                    "企微高级服务可覆盖 C 岗及专业人员，同时保留蓝领基础支持。",
                    "导入服务、系统对接和安全管控应与许可证谈判同步设计。",
                ],
            },
            {
                "component_id": "cmp-source",
                "component_type": "source-note",
                "text": _source_text(evidence_map),
            },
        ],
    }
    if template_package["template_id"] == "swiss-theme":
        slide_components["method_to_implementation"] = [
            {
                "component_id": "cmp-title",
                "component_type": "rich-title",
                "title": method_title,
                "accent_terms": ["工具定位", "成本边界"] if collaboration_case else ["方法论评估", "分阶段落地"],
            },
            {
                "component_id": "cmp-timeline",
                "component_type": "sa-timeline",
                "title": "四阶段实施路径",
                "steps": [{"label": title, "desc": body} for title, body in stages],
            },
            {
                "component_id": "cmp-summary",
                "component_type": "summary-card",
                "title": "实施约束",
                "items": _method_checklist(content_ir)[:4],
            },
        ]

    return {
        "schema_version": "1.0.0",
        "deck_id": "deck-ai-collaboration-roadmap",
        "template_id": template_package["template_id"],
        "slides": [
            {
                "schema_version": "1.0.0",
                "slide_id": slide["slide_id"],
                "template_layout_id": slide["template_layout_id"],
                "recipe_id": slide["recipe_id"],
                "components": slide_components[slide["slide_id"]],
            }
            for slide in slide_intent_ir["slides"]
        ],
    }
