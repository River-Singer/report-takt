from __future__ import annotations

from typing import Any


def build_slide_briefs(
    deck_blueprint: dict[str, Any],
    evidence_map: dict[str, Any],
) -> list[dict[str, Any]]:
    evidence_refs = [
        item["source_ref"]
        for item in evidence_map.get("evidence", [])
        if "source_ref" in item
    ]
    return [
        {
            "schema_version": "1.0.0",
            "slide_id": slide["slide_id"],
            "page_role": slide.get("slide_role", "content"),
            "template_layout_id": slide.get("template_layout_id", ""),
            "recipe_id": slide.get(
                "recipe_id", slide.get("template_layout_id", "")
            ),
            "title": slide.get("title", ""),
            "message": slide.get("objective", slide.get("title", "")),
            "semantic_primitives": slide.get("semantic_primitives", []),
            "evidence_refs": evidence_refs,
            "must_use_assets": [],
            "recommended_components": [],
            "speaker_note_intent": (
                "保留来源依据、管理判断和口播补充，正页只放结论与关键证据。"
            ),
        }
        for slide in deck_blueprint.get("slides", [])
    ]


def _count_visual_nodes(component_slide: dict[str, Any] | None) -> int:
    if not component_slide:
        return 0
    count = 0
    for component in component_slide.get("components", []):
        count += 1
        for key in ("items", "steps", "cells", "data", "metrics"):
            value = component.get(key)
            if isinstance(value, list):
                count += len(value)
    return count


def build_page_quality_review(
    slide_brief: dict[str, Any],
    *,
    composition_slide: dict[str, Any] | None = None,
    component_slide: dict[str, Any] | None = None,
    visual_asset_brief: dict[str, Any] | None = None,
    template_package: dict[str, Any] | None = None,
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    if not slide_brief.get("evidence_refs"):
        issues.append(
            {
                "severity": "warning",
                "code": "NO_EVIDENCE_REF",
                "message": "页面缺少证据引用。",
            }
        )

    recipe_id = slide_brief.get("recipe_id") or slide_brief.get(
        "template_layout_id"
    )
    recipes = {
        item.get("recipe_id"): item
        for item in (template_package or {}).get("topology_recipes", [])
    }
    recipe = recipes.get(recipe_id)
    if template_package and not recipe:
        issues.append(
            {
                "severity": "error",
                "code": "UNREGISTERED_TOPOLOGY_RECIPE",
                "message": f"页面引用了未注册的拓扑配方 {recipe_id}。",
            }
        )

    semantics = set(slide_brief.get("semantic_primitives", [])) | set(
        (recipe or {}).get("semantic_primitives", [])
    )
    min_visual_nodes = (
        2
        if semantics & {"image", "statement", "conclusion"}
        else 5
    )
    visual_nodes = _count_visual_nodes(component_slide)
    if component_slide is not None and visual_nodes < min_visual_nodes:
        issues.append(
            {
                "severity": "error",
                "code": "TOPOLOGY_TOO_SIMPLE",
                "message": (
                    f"页面只有 {visual_nodes} 个可视节点，未形成可解释的拓扑结构。"
                ),
            }
        )

    composition_connectors = (composition_slide or {}).get("connectors", [])
    component_types = {
        item.get("component_type")
        for item in (component_slide or {}).get("components", [])
    }
    if "system_relationship" in semantics:
        if "sa-relation" not in component_types:
            issues.append(
                {
                    "severity": "error",
                    "code": "SYSTEM_RELATION_COMPONENT_MISSING",
                    "message": "系统关系页必须包含 sa-relation。",
                }
            )
        if not composition_connectors:
            issues.append(
                {
                    "severity": "error",
                    "code": "SYSTEM_RELATION_CONNECTORS_MISSING",
                    "message": (
                        "系统关系页必须声明连接关系，并映射为 HTML SVG 与 PPTX 原生连接线。"
                    ),
                }
            )

    slots = (template_package or {}).get("image_slots", [])
    if isinstance(slots, dict):
        slots = slots.get("slots", [])
    has_slot = any(
        recipe_id in item.get("allowed_layouts", []) for item in slots
    )
    assets = (visual_asset_brief or {}).get("assets", [])
    if has_slot and not assets:
        issues.append(
            {
                "severity": "warning",
                "code": "VISUAL_ASSET_OPPORTUNITY_UNASSESSED",
                "message": (
                    "该版式有图片槽，但视觉资产导演没有给出复用、生成或省略决策。"
                ),
            }
        )

    blocking = next(
        (item for item in issues if item["severity"] == "error"),
        None,
    )
    return {
        "schema_version": "1.0.0",
        "slide_id": slide_brief["slide_id"],
        "approved_for_s6": blocking is None,
        "blocking_severity": "P1" if blocking else "none",
        "issues": issues,
        "repair_instructions": [
            item["message"]
            for item in issues
            if item["severity"] == "error"
        ],
        "checked_rules": [
            "evidence_refs",
            "registered_topology_recipe",
            "topology_complexity",
            "system_relation_mapping",
            "visual_asset_opportunity",
        ],
    }


def build_speaker_notes(
    slide_brief: dict[str, Any],
    evidence_map: dict[str, Any],
) -> dict[str, Any]:
    evidence_summary = "；".join(
        str(item.get("summary", ""))
        for item in evidence_map.get("evidence", [])
        if item.get("summary")
    )
    return {
        "schema_version": "1.0.0",
        "slide_id": slide_brief["slide_id"],
        "notes": [
            slide_brief.get("message", ""),
            (
                f"来源依据：{evidence_summary}"
                if evidence_summary
                else "来源依据：见 evidence_map。"
            ),
        ],
    }


def assemble_final_deck_json(
    *,
    run_context: dict[str, Any],
    company_ir: dict[str, Any],
    output_profile: dict[str, Any],
    deck_blueprint: dict[str, Any],
    component_ir: dict[str, Any],
    evidence_map: dict[str, Any],
    speaker_notes: list[dict[str, Any]],
    visual_asset_briefs: list[dict[str, Any]],
    template_package: dict[str, Any],
) -> dict[str, Any]:
    notes_by_slide = {item["slide_id"]: item for item in speaker_notes}
    blueprint_by_slide = {
        item["slide_id"]: item for item in deck_blueprint.get("slides", [])
    }
    assets_by_slide = {
        item["slide_id"]: item.get("assets", [])
        for item in visual_asset_briefs
    }
    slides = []
    for component_slide in component_ir.get("slides", []):
        slide_id = component_slide["slide_id"]
        blueprint = blueprint_by_slide.get(slide_id, {})
        notes = notes_by_slide.get(slide_id, {}).get("notes", [])
        components = []
        for component in component_slide.get("components", []):
            normalized = dict(component)
            normalized.setdefault(
                "component_id",
                f"{slide_id}-{normalized.get('component_type', 'component')}",
            )
            components.append(normalized)
        slides.append(
            {
                "slide_id": slide_id,
                "page_role": blueprint.get("slide_role", "content"),
                "template_layout_id": (
                    component_slide.get("template_layout_id")
                    or blueprint.get("template_layout_id", "")
                ),
                "recipe_id": (
                    component_slide.get("recipe_id")
                    or blueprint.get("recipe_id", "")
                ),
                "title": blueprint.get("title", slide_id),
                "message": blueprint.get(
                    "objective", blueprint.get("title", slide_id)
                ),
                "components": components,
                "speaker_notes": notes,
                "source_refs": [
                    item["source_ref"]
                    for item in evidence_map.get("evidence", [])
                    if "source_ref" in item
                ],
                "visual_asset_refs": assets_by_slide.get(slide_id, []),
            }
        )

    return {
        "schema_version": "1.0.0",
        "deck_id": deck_blueprint.get("deck_id", run_context["run_id"]),
        "title": deck_blueprint.get(
            "narrative", run_context.get("user_goal", "企业汇报材料")
        ),
        "company": company_ir.get("company", company_ir),
        "output_profile": output_profile,
        "template": {
            "template_id": template_package["template_id"],
            "template_name": template_package["template_name"],
            "layout_family": template_package["layout_family"],
            "adherence_mode": template_package["adherence_mode"],
            "design_tokens": template_package["design_tokens"],
            "validation_rules": template_package["validation_rules"],
        },
        "evidence_refs": evidence_map.get("evidence", []),
        "slides": slides,
    }
