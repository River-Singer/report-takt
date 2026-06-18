from __future__ import annotations

from typing import Any


def build_slide_briefs(
    deck_blueprint: dict[str, Any],
    evidence_map: dict[str, Any],
    *,
    page_visualization_plans: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    plans_by_slide = {
        item["slide_id"]: item
        for item in (page_visualization_plans or {}).get("slides", [])
    }
    briefs = []
    for slide in deck_blueprint.get("slides", []):
        slide_evidence_refs = [
            item["source_ref"]
            for item in evidence_map.get("evidence", [])
            if "source_ref" in item
            and (
                not item.get("slide_id")
                or item.get("slide_id") == slide["slide_id"]
            )
        ]
        if not slide_evidence_refs:
            slide_evidence_refs = [
                item["source_ref"]
                for item in evidence_map.get("evidence", [])
                if "source_ref" in item
            ]
        plan = plans_by_slide.get(slide["slide_id"], {})
        visual_strategy = plan.get("visual_strategy", {})
        briefs.append({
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
            "evidence_refs": slide_evidence_refs,
            "page_pattern": slide.get("page_pattern") or plan.get("page_pattern"),
            "page_pattern_selection": slide.get(
                "page_pattern_selection", {}
            ),
            "density_level": plan.get("density_level", "standard"),
            "must_use_assets": plan.get("must_use_assets", []),
            "key_entities": plan.get("key_entities", []),
            "visual_asset_requirements": plan.get(
                "visual_asset_requirements", []
            ),
            "must_show_numbers": plan.get("must_show_numbers", []),
            "required_visual_layers": plan.get("visual_layers", []),
            "recommended_components": [
                component
                for layer in plan.get("visual_layers", [])
                for component in layer.get("components", [])
            ],
            "relationship_graph_required": visual_strategy.get(
                "relationship_graph_required", False
            ),
            "data_viz_required": visual_strategy.get(
                "data_viz_required", False
            ),
            "management_takeaway_required": visual_strategy.get(
                "management_takeaway_required", bool(plan)
            ),
            "visual_dominance_ratio_target": visual_strategy.get(
                "visual_dominance_ratio_target", 0.45
            ),
            "min_non_chrome_components": visual_strategy.get(
                "min_non_chrome_components", 4
            ),
            "forbidden_degradation": plan.get(
                "forbidden_degradation", []
            ),
            "source_speaker_notes": slide.get("speaker_notes", []),
            "speaker_note_intent": (
                "保留来源依据、管理判断和口播补充，正页只放结论与关键证据。"
            ),
        }
        )
    return briefs


def _count_visual_nodes(component_slide: dict[str, Any] | None) -> int:
    if not component_slide:
        return 0
    count = 0
    for component in component_slide.get("components", []):
        count += 1
        content = (
            component.get("content")
            if isinstance(component.get("content"), dict)
            else {}
        )
        for key in ("items", "steps", "cells", "data", "metrics"):
            value = component.get(key)
            if value is None:
                value = content.get(key)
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
        if slide_brief.get("page_role") in {
            "cover",
            "section",
            "closing",
        }
        or semantics & {"image", "statement", "conclusion"}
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
    relationship_required = (
        bool(slide_brief["relationship_graph_required"])
        if "relationship_graph_required" in slide_brief
        else "system_relationship" in semantics
    )
    relationship_components = {
        "sa-relation",
        "relation-map",
        "process-lanes",
        "loop",
        "sa-process",
    }
    if relationship_required:
        if not (relationship_components & component_types):
            issues.append(
                {
                    "severity": "error",
                    "code": "SYSTEM_RELATION_COMPONENT_MISSING",
                    "message": "关系页必须包含关系图、流程、双轨或闭环组件。",
                }
            )
        if (
            "sa-relation" in component_types
            and not composition_connectors
        ):
            issues.append(
                {
                    "severity": "error",
                    "code": "SYSTEM_RELATION_CONNECTORS_MISSING",
                    "message": (
                        "系统关系页必须声明连接关系，并映射为 HTML SVG 与 PPTX 原生连接线。"
                    ),
                }
            )

    if slide_brief.get("data_viz_required") and not (
        {
            "metric-grid",
            "table",
            "sa-table",
            "funnel",
            "dv-bar",
            "dv-line",
            "chart",
            "matrix",
        }
        & component_types
    ):
        issues.append(
            {
                "severity": "error",
                "code": "DATA_VISUALIZATION_MISSING",
                "message": "页面存在关键数据，但没有数字卡、图表或表格。",
            }
        )

    if slide_brief.get("management_takeaway_required") and (
        "management-takeaway" not in component_types
        and slide_brief.get("page_role")
        not in {"cover", "section"}
    ):
        issues.append(
            {
                "severity": "error",
                "code": "MANAGEMENT_TAKEAWAY_MISSING",
                "message": "正文页缺少管理层结论条。",
            }
        )

    required_asset_ids = {
        item.get("asset_id")
        for item in slide_brief.get("must_use_assets", [])
        if item.get("asset_id")
    }
    actual_asset_ids = {
        item.get("asset_id")
        for item in (visual_asset_brief or {}).get("assets", [])
        if item.get("asset_id")
    }
    missing_assets = sorted(required_asset_ids - actual_asset_ids)
    if missing_assets:
        issues.append(
            {
                "severity": "error",
                "code": "MUST_USE_ASSET_MISSING",
                "message": f"必用素材未进入页面：{missing_assets}",
                "asset_ids": missing_assets,
            }
        )

    title = str(slide_brief.get("title", "")).strip()
    if (
        slide_brief.get("page_role") not in {"cover", "section"}
        and (not title or len(title) <= 8)
    ):
        issues.append(
            {
                "severity": "error",
                "code": "TITLE_NOT_EXECUTIVE_READY",
                "message": "标题仍是主题名，必须改为管理层判断句。",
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
        "passed": blocking is None,
        "decision": "approve" if blocking is None else "regenerate_required",
        "approved_for_s6": blocking is None,
        "approved_for_render": blocking is None,
        "approved_for_pptx_export": blocking is None,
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
            *slide_brief.get("source_speaker_notes", []),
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
    slide_briefs: list[dict[str, Any]],
    speaker_notes: list[dict[str, Any]],
    visual_asset_briefs: list[dict[str, Any]],
    template_package: dict[str, Any],
) -> dict[str, Any]:
    notes_by_slide = {item["slide_id"]: item for item in speaker_notes}
    blueprint_by_slide = {
        item["slide_id"]: item for item in deck_blueprint.get("slides", [])
    }
    briefs_by_slide = {
        item["slide_id"]: item for item in slide_briefs
    }
    assets_by_slide = {
        item["slide_id"]: item.get("assets", [])
        for item in visual_asset_briefs
    }
    slides = []
    for component_slide in component_ir.get("slides", []):
        slide_id = component_slide["slide_id"]
        blueprint = blueprint_by_slide.get(slide_id, {})
        brief = briefs_by_slide.get(slide_id, {})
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
                "page_pattern": blueprint.get("page_pattern"),
                "page_pattern_selection": blueprint.get(
                    "page_pattern_selection", {}
                ),
                "title": blueprint.get("title", slide_id),
                "original_title": blueprint.get(
                    "original_title",
                    blueprint.get("title", slide_id),
                ),
                "title_segments": blueprint.get("title_segments", []),
                "title_type": blueprint.get("title_type", "assertion"),
                "title_problem_diagnosis": blueprint.get(
                    "title_problem_diagnosis", {}
                ),
                "key_entities": brief.get("key_entities", []),
                "visual_asset_requirements": brief.get(
                    "visual_asset_requirements", []
                ),
                "must_use_assets": brief.get("must_use_assets", []),
                "must_show_numbers": brief.get("must_show_numbers", []),
                "required_visual_layers": brief.get(
                    "required_visual_layers", []
                ),
                "relationship_graph_required": brief.get(
                    "relationship_graph_required", False
                ),
                "visual_dominance_ratio_target": brief.get(
                    "visual_dominance_ratio_target", 0.45
                ),
                "forbidden_degradation": brief.get(
                    "forbidden_degradation", []
                ),
                "message": blueprint.get(
                    "objective", blueprint.get("title", slide_id)
                ),
                "components": components,
                "speaker_notes": notes,
                "source_refs": [
                    item["source_ref"]
                    for item in evidence_map.get("evidence", [])
                    if "source_ref" in item
                    and (
                        not item.get("slide_id")
                        or item.get("slide_id") == slide_id
                    )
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
