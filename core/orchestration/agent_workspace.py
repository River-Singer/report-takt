from __future__ import annotations

from typing import Any

from core.orchestration.deterministic_authoring import (
    build_component_ir,
    build_content_ir,
    build_deck_blueprint,
    build_evidence_map,
    build_slide_composition_ir,
    build_slide_intent_ir,
)
from core.orchestration.final_json_assembler import (
    assemble_final_deck_json,
    build_page_quality_review,
    build_slide_briefs,
    build_speaker_notes,
)
from core.orchestration.visual_asset_director import build_visual_asset_briefs
from core.storage import LocalFsArtifactStore
from core.verifier.template_recipe_verifier import validate_template_recipe_bindings


def build_source_assets(source: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "source_id": source.get("source_id", "src-001"),
        "assets": source.get("assets", []),
        "tables": source.get("tables", []),
        "images": source.get("images", []),
    }


def build_fact_table(content_ir: dict[str, Any]) -> dict[str, Any]:
    figures = content_ir.get("signals", {}).get("budget_figures", [])
    return {
        "schema_version": "1.0.0",
        "facts": [
            {
                "fact_id": f"fact-{idx:03d}",
                "label": item["label"],
                "value": item["value"],
                "source_ref": "src-001",
            }
            for idx, item in enumerate(figures, start=1)
        ],
    }


def run_agent_workspace(
    *,
    source: dict[str, Any],
    run_context: dict[str, Any],
    company_ir: dict[str, Any],
    output_profile: dict[str, Any],
    template_package: dict[str, Any],
    store: LocalFsArtifactStore,
) -> dict[str, Any]:
    source_manifest = {"schema_version": "1.0.0", "sources": [source]}
    store.write_json(
        "agent_workspace/source_manifest.json",
        source_manifest,
        artifact_type="source_manifest",
        created_by="material_inventory",
    )

    source_assets = build_source_assets(source)
    store.write_json(
        "agent_workspace/source_assets.json",
        source_assets,
        artifact_type="source_assets",
        created_by="asset_extraction",
        depends_on=["agent_workspace/source_manifest.json"],
    )

    content_ir = build_content_ir(source)
    evidence_map = build_evidence_map(source, content_ir)
    fact_table = build_fact_table(content_ir)
    store.write_json("agent_workspace/content_ir.json", content_ir, artifact_type="content_ir", created_by="material_inventory")
    store.write_json("agent_workspace/evidence_map.json", evidence_map, artifact_type="evidence_map", created_by="evidence_mapping")
    store.write_json("agent_workspace/fact_table.json", fact_table, artifact_type="fact_table", created_by="evidence_mapping")

    deck_blueprint = build_deck_blueprint(content_ir, template_package)
    slide_intent_ir = build_slide_intent_ir(deck_blueprint, template_package)
    slide_composition_ir = build_slide_composition_ir(slide_intent_ir, template_package)
    component_ir = build_component_ir(
        slide_intent_ir,
        slide_composition_ir,
        content_ir,
        evidence_map,
        template_package,
    )
    recipe_issues = validate_template_recipe_bindings(
        slide_intent_ir,
        slide_composition_ir,
        template_package,
    )
    store.write_json(
        "agent_workspace/template_recipe_validation.json",
        {
            "schema_version": "1.0.0",
            "passed": not any(item["severity"] == "error" for item in recipe_issues),
            "issues": recipe_issues,
        },
        artifact_type="verification_report",
        created_by="template_recipe_verifier",
    )
    if any(item["severity"] == "error" for item in recipe_issues):
        raise RuntimeError(f"Template recipe binding failed: {recipe_issues}")
    store.write_json("agent_workspace/deck_blueprint.json", deck_blueprint, artifact_type="deck_blueprint", created_by="deck_director")
    store.write_json("agent_workspace/slide_intent_ir.json", slide_intent_ir, artifact_type="slide_intent_ir", created_by="slide_brief")
    store.write_json("agent_workspace/slide_composition_ir.json", slide_composition_ir, artifact_type="slide_composition_ir", created_by="component_assembly")
    store.write_json("agent_workspace/component_ir.json", component_ir, artifact_type="component_ir", created_by="component_assembly")

    slide_briefs = build_slide_briefs(deck_blueprint, evidence_map)
    visual_asset_briefs, imagegen_action_manifest = build_visual_asset_briefs(
        slide_briefs=slide_briefs,
        template_package=template_package,
        run_context=run_context,
        source_assets=source_assets,
        store_run_dir=store.run_dir,
    )
    store.write_json(
        "agent_workspace/visual_asset_briefs.json",
        {"schema_version": "1.0.0", "slides": visual_asset_briefs},
        artifact_type="visual_asset_briefs",
        created_by="visual_asset_director",
    )
    store.write_json(
        "agent_workspace/imagegen_action_manifest.json",
        imagegen_action_manifest,
        artifact_type="imagegen_action_manifest",
        created_by="visual_asset_director",
    )
    compositions_by_slide = {
        item["slide_id"]: item
        for item in slide_composition_ir.get("slides", [])
    }
    components_by_slide = {
        item["slide_id"]: item for item in component_ir.get("slides", [])
    }
    assets_by_slide = {
        item["slide_id"]: item for item in visual_asset_briefs
    }
    page_reviews = [
        build_page_quality_review(
            brief,
            composition_slide=compositions_by_slide.get(brief["slide_id"]),
            component_slide=components_by_slide.get(brief["slide_id"]),
            visual_asset_brief=assets_by_slide.get(brief["slide_id"]),
            template_package=template_package,
        )
        for brief in slide_briefs
    ]
    speaker_notes = [build_speaker_notes(brief, evidence_map) for brief in slide_briefs]
    for brief in slide_briefs:
        store.write_json(
            f"agent_workspace/slide_briefs/{brief['slide_id']}.json",
            brief,
            artifact_type="slide_brief_ir",
            created_by="slide_brief",
        )
    for review in page_reviews:
        store.write_json(
            f"agent_workspace/page_reviews/{review['slide_id']}.json",
            review,
            artifact_type="page_quality_review",
            created_by="page_quality_critic",
        )
    blocking_reviews = [
        review for review in page_reviews if not review["approved_for_s6"]
    ]
    if blocking_reviews:
        raise RuntimeError(
            f"Page quality critic blocked rendering: {blocking_reviews}"
        )
    for notes in speaker_notes:
        store.write_json(
            f"agent_workspace/speaker_notes/{notes['slide_id']}.json",
            notes,
            artifact_type="speaker_notes_ir",
            created_by="speaker_notes",
        )

    final_deck_json = assemble_final_deck_json(
        run_context=run_context,
        company_ir=company_ir,
        output_profile=output_profile,
        deck_blueprint=deck_blueprint,
        component_ir=component_ir,
        evidence_map=evidence_map,
        speaker_notes=speaker_notes,
        visual_asset_briefs=visual_asset_briefs,
        template_package=template_package,
    )
    store.write_json(
        "agent_workspace/final_deck_json.json",
        final_deck_json,
        artifact_type="final_deck_json",
        created_by="final_json_assembler",
        depends_on=["agent_workspace/component_ir.json"],
    )

    skill_state = {
        "schema_version": "1.0.0",
        "run_id": run_context["run_id"],
        "atomic_skills": {
            "material_inventory": "completed",
            "evidence_mapping": "completed",
            "deck_director": "completed",
            "template_router": "completed",
            "slide_brief": "completed",
            "page_quality_critic": "completed",
            "visual_asset_director": "completed",
            "component_assembly": "completed",
            "speaker_notes": "completed",
            "final_json_assembler": "completed",
        },
    }
    store.write_json("agent_workspace/skill_state.json", skill_state, artifact_type="skill_state", created_by="agent_workspace")

    return {
        "source_manifest": source_manifest,
        "source_assets": source_assets,
        "content_ir": content_ir,
        "evidence_map": evidence_map,
        "fact_table": fact_table,
        "deck_blueprint": deck_blueprint,
        "slide_intent_ir": slide_intent_ir,
        "slide_composition_ir": slide_composition_ir,
        "component_ir": component_ir,
        "slide_briefs": slide_briefs,
        "page_reviews": page_reviews,
        "visual_asset_briefs": visual_asset_briefs,
        "imagegen_action_manifest": imagegen_action_manifest,
        "speaker_notes": speaker_notes,
        "final_deck_json": final_deck_json,
    }
