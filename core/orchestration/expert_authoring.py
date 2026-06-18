from __future__ import annotations

import re
from collections import defaultdict
from copy import deepcopy
from typing import Any

from core.orchestration.semantic_classifier import (
    select_page_pattern_for_slide as select_page_pattern,
)
from core.templates.page_patterns import PAGE_PATTERN_SPECS


TOPIC_ONLY_TITLES = {
    "背景介绍",
    "行业现状",
    "方案说明",
    "平台能力",
    "数据情况",
    "预算说明",
    "风险分析",
    "后续计划",
    "总结",
}
TITLE_ASSERTION_TERMS = {
    "表明",
    "形成",
    "需要",
    "需",
    "应",
    "建议",
    "不宜",
    "无法",
    "具备",
    "集中",
    "控制",
    "覆盖",
    "承担",
    "转向",
}
TITLE_ACCENT_TERMS = (
    "企微固基",
    "飞书增效",
    "企业微信",
    "飞书",
    "Teams",
    "WPS",
    "Jira",
    "3,000",
    "双平台并行",
    "申请准入",
    "活跃复盘",
    "动态回收",
    "场景治理",
    "效率提升",
    "复杂协同",
    "风险控制",
    "第一阶段",
)


def _title_type(title: str) -> str:
    if any(term in title for term in ("建议", "批准", "应")):
        return "decision"
    if "风险" in title:
        return "risk"
    if any(term in title for term in ("表明", "形成", "数据")):
        return "evidence"
    if any(term in title for term in ("对比", "更优", "不宜")):
        return "comparison"
    return "assertion"


def _slide_takeaway(slide: dict[str, Any]) -> str:
    body_lines = [
        str(item).strip() for item in slide.get("body_lines", [])
    ]
    labels = {
        "页面结论",
        "初步结论",
        "推荐决策表述",
        "管理层建议",
        "建议方向",
    }
    for index, line in enumerate(body_lines):
        if line in labels and index + 1 < len(body_lines):
            candidate = body_lines[index + 1]
            if candidate:
                return candidate
    return str(
        slide.get("objective") or slide.get("title", "")
    ).strip()


def _compress_title(title: str) -> str:
    replacements = (
        ("汽车行业普遍多协同平台并行", "汽车行业多平台并行"),
        ("也不适合", "不宜"),
        ("复杂协同场景中", "复杂协同中"),
        ("真实使用基础", "使用基础"),
        ("主要价值集中在", "价值聚焦"),
        ("第一阶段建议以", "首期建议以"),
        ("第一阶段", "首期"),
        ("短期重点是", "短期应推进"),
        ("当前阶段", "当前"),
        ("精细化管理机制", "精细化治理"),
        ("管理机制控制", "治理机制控制"),
        ("全部场景", "全场景"),
    )
    compressed = re.sub(r"\s+", " ", title).strip()
    for source, target in replacements:
        compressed = compressed.replace(source, target)
    return compressed


def _fit_candidate(title: str, section_name: str) -> str:
    candidate = _compress_title(title)
    if len(candidate) > 42:
        candidate = candidate.replace("“", "").replace("”", "")
    if len(candidate) <= 42:
        return candidate
    clauses = [
        item.strip()
        for item in re.split(r"[，；。]", candidate)
        if item.strip()
    ]
    if len(clauses) >= 2:
        joined = f"{clauses[0]}，{clauses[1]}"
        if len(joined) <= 42:
            return joined
    fallback = f"{section_name}需形成明确管理判断与行动边界"
    return fallback if len(fallback) <= 42 else fallback[:42]


def _accent_segments(title: str) -> list[dict[str, str]]:
    max_accent_chars = max(2, int(len(title) * 0.35))
    accent = next(
        (
            term
            for term in TITLE_ACCENT_TERMS
            if term in title and len(term) <= max_accent_chars
        ),
        "",
    )
    if not accent:
        plain = re.sub(
            r"^(建议|首期|管理层需|应|需)",
            "",
            title,
        ).lstrip("：， ")
        accent = re.split(r"[，：；]", plain, maxsplit=1)[0][:6]
    if not accent or accent not in title:
        return [{"text": title, "style": "title-main"}]
    before, after = title.split(accent, 1)
    segments = []
    if before:
        segments.append({"text": before, "style": "title-main"})
    segments.append({"text": accent, "style": "title-accent"})
    if after:
        segments.append({"text": after, "style": "title-main"})
    return segments


def build_title_refine_ir(
    deck_blueprint: dict[str, Any],
) -> dict[str, Any]:
    slides = []
    for slide in deck_blueprint.get("slides", []):
        original_title = str(slide.get("title", "")).strip()
        section_name = str(
            slide.get("section_name")
            or slide.get("slide_role")
            or "本页"
        ).strip()
        core_message = _slide_takeaway(slide)
        is_cover = slide.get("slide_role") == "cover"
        is_topic_only = (
            original_title in TOPIC_ONLY_TITLES
            or (len(original_title) <= 8 and not is_cover)
        )
        has_assertion = any(
            term in original_title for term in TITLE_ASSERTION_TERMS
        )
        is_too_long = len(original_title) > 34
        compressed = _fit_candidate(original_title, section_name)
        if is_topic_only:
            stable = _fit_candidate(
                core_message
                if core_message != original_title
                else f"需明确{original_title}的管理判断与行动边界",
                section_name,
            )
        else:
            stable = compressed
        consulting = _fit_candidate(
            (
                stable
                if stable.startswith("关键判断：")
                else f"关键判断：{stable}"
            ),
            section_name,
        )
        management = _fit_candidate(
            (
                stable
                if any(
                    term in stable for term in ("建议", "批准", "应", "需")
                )
                else f"管理层需据此明确{section_name}的后续行动"
            ),
            section_name,
        )
        candidates = [
            {
                "candidate_type": "steady",
                "title": stable,
                "rationale": "保留原始事实判断并压缩冗余表达。",
            },
            {
                "candidate_type": "consulting",
                "title": consulting,
                "rationale": "突出本页需要传达的核心判断。",
            },
            {
                "candidate_type": "management_decision",
                "title": management,
                "rationale": "明确管理层需要形成的决策或行动。",
            },
        ]
        recommended = (
            original_title
            if is_cover
            else stable
            if is_topic_only or is_too_long or compressed != original_title
            else original_title
        )
        segments = _accent_segments(recommended)
        accent_chars = sum(
            len(item["text"])
            for item in segments
            if item["style"] == "title-accent"
        )
        title_takeaway_duplicate = (
            bool(core_message)
            and core_message.strip("。")
            == recommended.strip("。")
        )
        repair_notes = []
        if is_topic_only:
            repair_notes.append("原标题是主题名，已改为管理判断句。")
        if is_too_long:
            repair_notes.append("原标题偏长，已压缩冗余表达。")
        if not has_assertion and not is_cover:
            repair_notes.append("原标题判断性偏弱，候选标题补充了行动导向。")
        slides.append(
            {
                "schema_version": "1.0.0",
                "role": "title_refiner",
                "slide_id": slide["slide_id"],
                "original_title": original_title,
                "title_problem_diagnosis": {
                    "is_topic_only": is_topic_only,
                    "has_assertion": has_assertion,
                    "has_decision_relevance": any(
                        term in original_title
                        for term in ("建议", "批准", "应", "需")
                    ),
                    "is_too_long": is_too_long,
                    "title_takeaway_duplicate": title_takeaway_duplicate,
                },
                "core_message": core_message,
                "candidate_titles": candidates,
                "recommended_title": {
                    "title": recommended,
                    "title_type": _title_type(recommended),
                    "max_lines": 2,
                    "estimated_cn_chars": len(recommended),
                    "segments": segments,
                },
                "forbidden_alternatives": sorted(TOPIC_ONLY_TITLES),
                "quality_check": {
                    "is_conclusion_first": (
                        is_cover
                        or any(
                            term in recommended
                            for term in TITLE_ASSERTION_TERMS
                        )
                    ),
                    "is_executive_ready": is_cover or not is_topic_only,
                    "is_under_length_limit": len(recommended) <= 42,
                    "has_accent_segments": any(
                        item["style"] == "title-accent"
                        for item in segments
                    ),
                    "accent_ratio_ok": (
                        not recommended
                        or accent_chars / len(recommended) <= 0.35
                    ),
                    "changed_from_original": recommended != original_title,
                    "repair_notes": repair_notes,
                },
            }
        )
    return {"schema_version": "1.0.0", "slides": slides}


def apply_title_refinements(
    deck_blueprint: dict[str, Any],
    title_refine_ir: dict[str, Any],
) -> dict[str, Any]:
    refined = deepcopy(deck_blueprint)
    refinements = {
        item["slide_id"]: item
        for item in title_refine_ir.get("slides", [])
    }
    for slide in refined.get("slides", []):
        refinement = refinements.get(slide["slide_id"])
        if not refinement:
            continue
        recommended = refinement.get("recommended_title", {})
        title = str(recommended.get("title", "")).strip()
        if not title:
            continue
        slide["original_title"] = slide.get("title", "")
        slide["title"] = title
        slide["title_segments"] = recommended.get("segments", [])
        slide["title_type"] = recommended.get("title_type", "assertion")
        slide["title_problem_diagnosis"] = refinement.get(
            "title_problem_diagnosis", {}
        )
    return refined


def _required_asset_slides(deck_blueprint: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for slide in deck_blueprint.get("slides", []):
        body = " ".join(slide.get("body_lines", []))
        pattern = select_page_pattern(slide)
        if pattern in {
            "platform-value-composite",
            "dual-track-migration-roadmap",
        }:
            continue
        if (
            "使用用户提供" in body
            or "可使用用户提供" in body
            or "用户给的" in body
        ):
            result.append(slide["slide_id"])
    return result


def _asset_context_score(asset: dict[str, Any], slide: dict[str, Any]) -> int:
    context = str(asset.get("context", ""))
    slide_text = " ".join(
        [
            str(slide.get("section_name", "")),
            str(slide.get("title", "")),
            *[str(item) for item in slide.get("body_lines", [])],
        ]
    )
    terms = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z]{3,}", context)
    return sum(1 for term in set(terms) if term in slide_text)


ENTITY_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "entity_id": "saic-volkswagen",
        "name": "上汽大众",
        "aliases": ["上汽大众", "SAIC VOLKSWAGEN"],
        "entity_type": "company",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "saic-motor",
        "name": "上汽集团",
        "aliases": ["上汽集团", "SAIC Motor"],
        "entity_type": "company",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "volkswagen-china",
        "name": "大众中国",
        "aliases": ["大众中国", "Volkswagen China"],
        "entity_type": "company",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "feishu",
        "name": "飞书",
        "aliases": ["飞书", "Lark"],
        "entity_type": "platform",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "wecom",
        "name": "企业微信",
        "aliases": ["企业微信", "企微", "WeCom"],
        "entity_type": "platform",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "microsoft-teams",
        "name": "Teams",
        "aliases": ["Teams", "Microsoft Teams"],
        "entity_type": "platform",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "jira",
        "name": "Jira",
        "aliases": ["Jira"],
        "entity_type": "software",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "wps",
        "name": "WPS",
        "aliases": ["WPS"],
        "entity_type": "software",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "dingtalk",
        "name": "钉钉",
        "aliases": ["钉钉", "DingTalk"],
        "entity_type": "platform",
        "preferred_visual": "official_logo_or_text_badge",
    },
    {
        "entity_id": "supplier",
        "name": "供应商",
        "aliases": ["供应商", "研发伙伴"],
        "entity_type": "organization_role",
        "preferred_visual": "neutral_icon",
    },
    {
        "entity_id": "dealer",
        "name": "经销商",
        "aliases": ["经销商"],
        "entity_type": "organization_role",
        "preferred_visual": "neutral_icon",
    },
    {
        "entity_id": "foreign-party",
        "name": "外方",
        "aliases": ["外方", "涉外", "德国同事"],
        "entity_type": "organization_role",
        "preferred_visual": "neutral_icon",
    },
)


def _slide_text(slide: dict[str, Any]) -> str:
    return " ".join(
        [
            str(slide.get("section_name", "")),
            str(slide.get("title", "")),
            str(slide.get("objective", "")),
            *[str(item) for item in slide.get("body_lines", [])],
        ]
    )


def _asset_render_strategy(asset: dict[str, Any]) -> dict[str, Any]:
    width = int(asset.get("pixel_width", 0) or 0)
    height = int(asset.get("pixel_height", 0) or 0)
    context = str(asset.get("context", ""))
    text_density_score = min(
        1.0,
        (
            len(context) / 240
            + sum(char.isdigit() for char in context) / 24
            + (
                0.3
                if any(
                    term in context
                    for term in (
                        "流程",
                        "关系",
                        "架构",
                        "表格",
                        "预算",
                        "指标",
                    )
                )
                else 0
            )
        ),
    )
    projected_scale = 560 / width if width else 1.0
    if width and width < 720:
        risk = "high"
        strategy = "redraw_native"
    elif (
        text_density_score >= 0.65
        and projected_scale < 0.38
    ):
        risk = "high"
        strategy = "split_detail"
    elif text_density_score >= 0.45:
        risk = "medium"
        strategy = "crop_annotate"
    elif width and height and max(width / height, height / width) > 2.4:
        risk = "medium"
        strategy = "crop_annotate"
    else:
        risk = "low"
        strategy = "use_as_is"
    return {
        "strategy": strategy,
        "readability_risk": risk,
        "annotation_required": strategy in {
            "crop_annotate",
            "split_detail",
            "redraw_native",
        },
        "redraw_required_if_unreadable": True,
        "original_pixel_width": width,
        "original_pixel_height": height,
        "projected_scale_at_560px": round(projected_scale, 3),
        "text_density_score": round(text_density_score, 3),
        "minimum_readable_width_px": (
            720 if risk == "high" else 560 if risk == "medium" else 320
        ),
    }


def _detect_entity_visual_candidates(
    slides: list[dict[str, Any]],
    images: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    candidates = []
    for entity in ENTITY_CATALOG:
        aliases = entity["aliases"]
        mentioned_slide_ids = []
        key_slide_ids = []
        for slide in slides:
            text = _slide_text(slide)
            if not any(alias.lower() in text.lower() for alias in aliases):
                continue
            mentioned_slide_ids.append(slide["slide_id"])
            title_context = " ".join(
                [
                    str(slide.get("section_name", "")),
                    str(slide.get("title", "")),
                ]
            )
            if any(
                alias.lower() in title_context.lower()
                for alias in aliases
            ):
                key_slide_ids.append(slide["slide_id"])
        if not mentioned_slide_ids:
            continue
        matching_asset_ids = [
            asset["asset_id"]
            for asset in images
            if any(
                alias.lower()
                in str(asset.get("context", "")).lower()
                for alias in aliases
            )
        ]
        relationship_slide_ids = [
            slide["slide_id"]
            for slide in slides
            if slide["slide_id"] in mentioned_slide_ids
            and any(
                component in (
                    PAGE_PATTERN_SPECS.get(
                        select_page_pattern(slide) or "", {}
                    ).get("components", [])
                )
                for component in ("relation-map", "process-lanes", "loop")
            )
        ]
        visual_required = bool(key_slide_ids) or entity["entity_type"] in {
            "company",
            "platform",
            "software",
        } or bool(relationship_slide_ids)
        candidates.append(
            {
                "entity_id": entity["entity_id"],
                "entity_name": entity["name"],
                "entity_type": entity["entity_type"],
                "aliases_detected": [
                    alias
                    for alias in aliases
                    if any(
                        alias.lower() in _slide_text(slide).lower()
                        for slide in slides
                    )
                ],
                "mentioned_slide_ids": mentioned_slide_ids,
                "key_slide_ids": key_slide_ids,
                "relationship_slide_ids": relationship_slide_ids,
                "is_key_entity": bool(key_slide_ids),
                "visual_required": visual_required,
                "preferred_visual": entity["preferred_visual"],
                "matching_asset_ids": matching_asset_ids,
                "selected_strategy": (
                    "reuse_source"
                    if matching_asset_ids
                    else "neutral_icon"
                    if entity["entity_type"] == "organization_role"
                    else "official_asset_search_then_text_badge"
                ),
                "rights_policy": (
                    "do_not_recreate_or_impersonate_logo; "
                    "use_official_source_or_text_badge"
                ),
            }
        )
    return candidates


def build_visual_asset_plan(
    deck_blueprint: dict[str, Any],
    source_assets: dict[str, Any],
) -> dict[str, Any]:
    slides = deck_blueprint.get("slides", [])
    slide_by_id = {slide["slide_id"]: slide for slide in slides}
    required_slide_ids = _required_asset_slides(deck_blueprint)
    images = [dict(item) for item in source_assets.get("images", [])]
    entity_candidates = _detect_entity_visual_candidates(slides, images)
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for image in images:
        grouped[str(image.get("source_document", ""))].append(image)

    assignments: dict[str, list[str]] = defaultdict(list)
    for document_images in grouped.values():
        document_images.sort(key=lambda item: int(item.get("source_order", 0)))
        unassigned_slides = list(required_slide_ids)
        for asset in document_images:
            scored = sorted(
                (
                    (_asset_context_score(asset, slide_by_id[slide_id]), slide_id)
                    for slide_id in unassigned_slides
                ),
                reverse=True,
            )
            if scored and scored[0][0] > 0:
                slide_id = scored[0][1]
            elif unassigned_slides:
                slide_id = unassigned_slides[0]
            else:
                continue
            assignments[asset["asset_id"]].append(slide_id)
            if slide_id in unassigned_slides:
                unassigned_slides.remove(slide_id)

    pattern_assets: dict[str, str] = {}
    assets_by_id = {item["asset_id"]: item for item in images}
    for asset in images:
        for slide_id in assignments.get(asset["asset_id"], []):
            pattern = select_page_pattern(slide_by_id[slide_id])
            if pattern:
                current_id = pattern_assets.get(pattern)
                current = assets_by_id.get(current_id, {})
                current_area = int(current.get("pixel_width", 0)) * int(
                    current.get("pixel_height", 0)
                )
                candidate_area = int(asset.get("pixel_width", 0)) * int(
                    asset.get("pixel_height", 0)
                )
                if current_id is None or candidate_area > current_area:
                    pattern_assets[pattern] = asset["asset_id"]
    for asset_id, slide_ids in list(assignments.items()):
        assignments[asset_id] = [
            slide_id
            for slide_id in slide_ids
            if pattern_assets.get(
                select_page_pattern(slide_by_id[slide_id]) or ""
            )
            in {None, asset_id}
        ]
    if "jira-feishu-collaboration-flow" in pattern_assets:
        pattern_assets.setdefault(
            "platform-value-composite",
            pattern_assets["jira-feishu-collaboration-flow"],
        )
    for slide in slides:
        pattern = select_page_pattern(slide)
        asset_id = pattern_assets.get(pattern or "")
        if asset_id and slide["slide_id"] not in assignments[asset_id]:
            assignments[asset_id].append(slide["slide_id"])

    assessments = []
    for asset in images:
        slide_ids = assignments.get(asset["asset_id"], [])
        context = str(asset.get("context", ""))
        render_strategy = _asset_render_strategy(asset)
        assessments.append(
            {
                **asset,
                "content_summary": (
                    context[:160]
                    if context
                    else f"{asset.get('source_document', '来源文档')}中的图片"
                ),
                "contains_numbers": asset.get(
                    "contains_numbers",
                    any(char.isdigit() for char in context),
                ),
                "contains_relationships": asset.get(
                    "contains_relationships",
                    any(
                        term in context
                        for term in ("关系", "协同", "并行", "连接", "流程")
                    ),
                ),
                "contains_comparison": asset.get(
                    "contains_comparison",
                    any(
                        term in context
                        for term in ("对比", "竞品", "比较")
                    ),
                ),
                "contains_timeline": asset.get(
                    "contains_timeline",
                    any(
                        term in context
                        for term in ("时间", "阶段", "推进")
                    ),
                ),
                "contains_decision_evidence": asset.get(
                    "contains_decision_evidence",
                    any(
                        term in context
                        for term in ("预算", "建议", "决策", "账号", "试用")
                    ),
                ),
                "must_preserve": asset.get("must_preserve", True),
                "recommended_slide_ids": slide_ids,
                "recommended_role": (
                    "main_evidence_image"
                    if slide_ids
                    else "appendix_asset"
                ),
                "required_annotations": (
                    ["图例", "重点标注", "管理层结论条"]
                    if slide_ids
                    else []
                ),
                "asset_render_strategy": render_strategy,
                "forbidden_degradation": asset.get(
                    "forbidden_degradation",
                    [
                        "image_to_text_cards",
                        "diagram_to_bullets",
                        "table_to_summary_only",
                    ],
                ),
            }
        )
    search_requests = [
        {
            "request_id": f"search-{item['entity_id']}",
            "entity_id": item["entity_id"],
            "entity_name": item["entity_name"],
            "query": (
                f"{item['entity_name']} official logo icon brand assets"
            ),
            "source_preference": "official_source",
            "usage": "legend_or_node_icon",
            "rights_check_required": True,
        }
        for item in entity_candidates
        if item["visual_required"]
        and not item["matching_asset_ids"]
        and item["entity_type"] in {"company", "platform", "software"}
    ]
    fallback_draw_plan = [
        {
            "entity_id": item["entity_id"],
            "entity_name": item["entity_name"],
            "slide_ids": (
                item["key_slide_ids"] or item["mentioned_slide_ids"]
            ),
            "strategy": (
                "neutral_icon"
                if item["entity_type"] == "organization_role"
                else "text_badge"
            ),
            "instruction": (
                "无法确认授权素材时使用中性图标或官方名称文字徽标，"
                "不得仿冒 Logo。"
            ),
        }
        for item in entity_candidates
        if item["visual_required"] and not item["matching_asset_ids"]
    ]
    return {
        "schema_version": "1.0.0",
        "role": "visual_asset_scout",
        "visual_asset_summary": {
            "total_entities_detected": len(entity_candidates),
            "assets_required": len(
                [item for item in assessments if item["recommended_slide_ids"]]
            ),
            "must_preserve_assets": len(
                [item for item in assessments if item.get("must_preserve")]
            ),
            "search_required": bool(search_requests),
        },
        "entity_visual_candidates": entity_candidates,
        "source_asset_assessment": assessments,
        "search_requests": search_requests,
        "selected_assets": [
            item for item in assessments if item["recommended_slide_ids"]
        ],
        "fallback_draw_plan": fallback_draw_plan,
        "quality_check": {
            "missing_critical_assets": [
                slide_id
                for slide_id in required_slide_ids
                if not any(
                    slide_id in item["recommended_slide_ids"]
                    for item in assessments
                )
            ],
            "assets_requiring_user_confirmation": [],
            "rights_or_source_risks": [],
            "notes_for_page_visualization_planner": [
                (
                    f"{item['entity_name']} 在 "
                    f"{len(item['mentioned_slide_ids'])} 页出现，"
                    f"建议使用 {item['selected_strategy']}。"
                )
                for item in entity_candidates
                if item["visual_required"]
            ],
        },
    }


def _numbers(
    text: str,
    *,
    display_as: str = "metric_card",
) -> list[dict[str, str]]:
    matches = re.findall(
        r"(?P<label>[\u4e00-\u9fffA-Za-z /]+?)\s*[|：:]\s*"
        r"(?P<value>\d[\d,.]*(?:\s*[万%人分篇条元年个月RMB/-]+)?)",
        text,
    )
    result = []
    for index, (label, value) in enumerate(matches[:8], start=1):
        result.append(
            {
                "number_id": f"number-{index:02d}",
                "label": label.strip()[-20:],
                "value": value.strip(),
                "display_as": display_as,
                "reason": "来源材料中的关键数字必须上屏。",
            }
        )
    return result


def build_page_visualization_plans(
    deck_blueprint: dict[str, Any],
    visual_asset_plan: dict[str, Any],
) -> dict[str, Any]:
    assets_by_slide: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for asset in visual_asset_plan.get("source_asset_assessment", []):
        for slide_id in asset.get("recommended_slide_ids", []):
            assets_by_slide[slide_id].append(asset)
    entities_by_slide: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entity in visual_asset_plan.get("entity_visual_candidates", []):
        for slide_id in entity.get("mentioned_slide_ids", []):
            entities_by_slide[slide_id].append(entity)
    plans = []
    for slide in deck_blueprint.get("slides", []):
        pattern = slide.get("page_pattern") or select_page_pattern(slide)
        spec = PAGE_PATTERN_SPECS.get(pattern or "")
        if not spec:
            continue
        component_types = spec["components"]
        relationship_required = any(
            item in component_types
            for item in ("relation-map", "process-lanes", "loop")
        )
        data_required = any(
            item in component_types
            for item in ("metric-grid", "table", "funnel")
        )
        must_use_assets = [
            {
                "asset_id": asset["asset_id"],
                "usage": asset.get(
                    "recommended_role", "main_evidence_image"
                ),
                "annotation_needed": True,
                "reason": "用户提供的证据型图片必须保留。",
                "asset_render_strategy": asset.get(
                    "asset_render_strategy", {}
                ),
                "forbidden_degradation": asset.get(
                    "forbidden_degradation", []
                ),
            }
            for asset in assets_by_slide.get(slide["slide_id"], [])
        ]
        key_entities = [
            {
                "entity_id": entity["entity_id"],
                "entity_name": entity["entity_name"],
                "entity_type": entity["entity_type"],
                "is_key_entity": entity["is_key_entity"],
                "visual_required": entity["visual_required"],
                "selected_strategy": entity["selected_strategy"],
                "preferred_visual": entity["preferred_visual"],
                "matching_asset_ids": entity["matching_asset_ids"],
            }
            for entity in entities_by_slide.get(slide["slide_id"], [])
        ]
        visual_asset_requirements = [
            {
                "entity_id": entity["entity_id"],
                "entity_name": entity["entity_name"],
                "required_role": (
                    "node_icon"
                    if relationship_required
                    else "legend"
                ),
                "strategy": entity["selected_strategy"],
                "fallback": (
                    "neutral_icon"
                    if entity["entity_type"] == "organization_role"
                    else "text_badge"
                ),
            }
            for entity in key_entities
            if entity["visual_required"]
        ]
        plans.append(
            {
                "schema_version": "1.0.0",
                "role": "page_visualization_planner",
                "slide_id": slide["slide_id"],
                "page_pattern": pattern,
                "template_layout_id": spec["layout_id"],
                "recipe_id": spec["layout_id"],
                "density_level": spec["density"],
                "core_message": slide.get("objective", slide.get("title", "")),
                "information_layers": {
                    "assertion_layer": True,
                    "data_layer": data_required,
                    "relationship_layer": relationship_required,
                    "comparison_layer": "matrix" in component_types,
                    "timeline_layer": any(
                        item in component_types
                        for item in ("timeline", "process-lanes")
                    ),
                    "asset_layer": bool(
                        must_use_assets or visual_asset_requirements
                    ),
                    "decision_layer": True,
                    "speaker_note_layer": True,
                },
                "visual_strategy": {
                    "visual_dominance_ratio_target": spec[
                        "visual_dominance_ratio"
                    ],
                    "min_non_chrome_components": max(
                        4, len(component_types) - 1
                    ),
                    "primary_visual_type": (
                        "image"
                        if "image-panel" in component_types
                        else "relationship_graph"
                        if relationship_required
                        else "table"
                        if "table" in component_types
                        else "matrix"
                    ),
                    "relationship_graph_required": relationship_required,
                    "data_viz_required": data_required,
                    "table_required": "table" in component_types,
                    "image_annotation_required": bool(must_use_assets),
                    "management_takeaway_required": True,
                },
                "visual_layers": [
                    {
                        "layer_id": f"layer-{index:02d}",
                        "layer_role": (
                            "title"
                            if component == "rich-title"
                            else "callout"
                            if component == "management-takeaway"
                            else "main_visual"
                        ),
                        "purpose": component,
                        "preferred_zone": "full",
                        "required": True,
                        "components": [
                            {
                                "component_id": f"planned-{component}",
                                "component_type": component,
                                "component_role": component,
                                "content_source": "slide_source",
                                "why_needed": "注册页面模式的必需视觉层。",
                                "pptx_compatible": True,
                                "may_degrade": False,
                            }
                        ],
                    }
                    for index, component in enumerate(
                        component_types, start=1
                    )
                ],
                "must_use_assets": must_use_assets,
                "key_entities": key_entities,
                "visual_asset_requirements": visual_asset_requirements,
                "must_show_numbers": _numbers(
                    " ".join(slide.get("body_lines", [])),
                    display_as=(
                        "metric_card"
                        if "metric-grid" in component_types
                        else "table"
                        if "table" in component_types
                        else "annotation"
                    ),
                ),
                "forbidden_degradation": [
                    "text_only_slide",
                    "single_topology_only",
                    "one_big_table_only",
                    "diagram_to_text_cards",
                    "table_to_text_summary",
                    "image_to_generic_cards",
                    "relationship_to_bullets",
                ],
                "needs_split_or_human_review": {
                    "needed": False,
                    "reason": "",
                    "suggested_split": [],
                },
            }
        )
    return {"schema_version": "1.0.0", "slides": plans}
