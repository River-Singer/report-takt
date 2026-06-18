from __future__ import annotations

from pathlib import Path
from typing import Any

from core.ingestion.docx_reader import extract_docx_media
from core.ir.validators import validate_ir
from core.orchestration.deterministic_authoring import (
    build_component_ir,
    build_content_ir,
    build_deck_blueprint,
    build_evidence_map,
    build_slide_composition_ir,
    build_slide_intent_ir,
)
from core.orchestration.expert_authoring import (
    apply_title_refinements,
    build_page_visualization_plans,
    build_title_refine_ir,
    build_visual_asset_plan,
)
from core.orchestration.final_json_assembler import (
    assemble_final_deck_json,
    build_page_quality_review,
    build_slide_briefs,
    build_speaker_notes,
)
from core.orchestration.runtime_trace import (
    ExpertRuntimeTracer,
    derive_skill_state,
)
from core.orchestration.visual_asset_director import build_visual_asset_briefs
from core.storage import LocalFsArtifactStore
from core.verifier.template_recipe_verifier import validate_template_recipe_bindings
from core.verifier.source_coverage_verifier import (
    validate_source_slide_coverage,
)


def _validate_workspace_artifact(
    store: LocalFsArtifactStore,
    schema_name: str,
    document: dict[str, Any],
    *,
    suffix: str,
) -> str:
    report = validate_ir(schema_name, document)
    record = store.write_json(
        f"trace_logs/validator_logs/{schema_name}.{suffix}.validation.json",
        report,
        artifact_type="json_validation_report",
        created_by="json_quality_gate",
    )
    if not report["passed"]:
        raise RuntimeError(
            f"{schema_name} failed validation for {suffix}: "
            f"{report['issues']}"
        )
    return record.artifact_id


def build_source_assets(
    source: dict[str, Any],
    store: LocalFsArtifactStore | None = None,
) -> dict[str, Any]:
    extracted_images: list[dict[str, Any]] = []
    source_paths = [
        source.get("source_path"),
        *[
            item.get("source_path")
            for item in source.get("supporting_files", [])
            if isinstance(item, dict)
        ],
    ]
    if store is not None:
        output_dir = store.run_dir / "agent_workspace" / "source_assets"
        source_index = 0
        for raw_path in source_paths:
            if not raw_path:
                continue
            path = Path(raw_path)
            if path.suffix.lower() != ".docx" or not path.exists():
                continue
            source_index += 1
            for asset in extract_docx_media(
                path,
                output_dir,
                source_index=source_index,
            ):
                logical_path = str(
                    Path(asset["resolved_path"]).relative_to(store.run_dir)
                ).replace("\\", "/")
                store.register_file(
                    logical_path,
                    artifact_type="source_visual_asset",
                    created_by="asset_extraction",
                )
                extracted_images.append(asset)
    return {
        "schema_version": "1.0.0",
        "source_id": source.get("source_id", "src-001"),
        "assets": source.get("assets", []),
        "tables": source.get("tables", []),
        "images": [*source.get("images", []), *extracted_images],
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
    tracer = ExpertRuntimeTracer(run_context["run_id"])
    tracer.skip(
        "global_charter",
        "policy_is_embedded_in_the_runtime_contract",
    )
    for role_id in (
        "template_distiller",
        "template_distiller_editorial_magazine",
        "template_distiller_swiss",
    ):
        tracer.skip(
            role_id,
            "prebuilt_template_package_selected_for_this_run",
        )

    tracer.begin("material_inventory")
    source_manifest = {"schema_version": "1.0.0", "sources": [source]}
    source_manifest_record = store.write_json(
        "agent_workspace/source_manifest.json",
        source_manifest,
        artifact_type="source_manifest",
        created_by="material_inventory",
    )

    tracer.begin(
        "asset_extraction",
        input_artifact_ids=[source_manifest_record.artifact_id],
    )
    source_assets = build_source_assets(source, store)
    source_assets_record = store.write_json(
        "agent_workspace/source_assets.json",
        source_assets,
        artifact_type="source_assets",
        created_by="asset_extraction",
        depends_on=["agent_workspace/source_manifest.json"],
    )
    tracer.complete(
        "asset_extraction",
        output_artifact_ids=[source_assets_record.artifact_id],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=["source_assets.images", "source_assets.tables"],
    )

    content_ir = build_content_ir(source)
    content_record = store.write_json(
        "agent_workspace/content_ir.json",
        content_ir,
        artifact_type="content_ir",
        created_by="material_inventory",
    )
    tracer.complete(
        "material_inventory",
        output_artifact_ids=[
            source_manifest_record.artifact_id,
            source_assets_record.artifact_id,
            content_record.artifact_id,
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=[
            "source_manifest",
            "source_assets",
            "content_ir",
        ],
    )

    tracer.begin(
        "evidence_mapping",
        input_artifact_ids=[
            source_manifest_record.artifact_id,
            source_assets_record.artifact_id,
            content_record.artifact_id,
        ],
    )
    evidence_map = build_evidence_map(source, content_ir)
    fact_table = build_fact_table(content_ir)
    evidence_record = store.write_json(
        "agent_workspace/evidence_map.json",
        evidence_map,
        artifact_type="evidence_map",
        created_by="evidence_mapping",
    )
    fact_record = store.write_json(
        "agent_workspace/fact_table.json",
        fact_table,
        artifact_type="fact_table",
        created_by="evidence_mapping",
    )
    tracer.complete(
        "evidence_mapping",
        output_artifact_ids=[
            evidence_record.artifact_id,
            fact_record.artifact_id,
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=["evidence_refs", "fact_table"],
    )

    tracer.begin(
        "deck_director",
        input_artifact_ids=[
            evidence_record.artifact_id,
            fact_record.artifact_id,
        ],
    )
    tracer.begin(
        "layout_router",
        input_artifact_ids=[evidence_record.artifact_id],
    )
    deck_blueprint = build_deck_blueprint(content_ir, template_package)
    deck_blueprint_record = store.write_json(
        "agent_workspace/deck_blueprint.json",
        deck_blueprint,
        artifact_type="deck_blueprint",
        created_by="deck_director",
    )
    tracer.complete(
        "deck_director",
        output_artifact_ids=[deck_blueprint_record.artifact_id],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=["slides", "narrative"],
    )
    tracer.complete(
        "layout_router",
        output_artifact_ids=[deck_blueprint_record.artifact_id],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=[
            "slides[].template_layout_id",
            "slides[].recipe_id",
            "slides[].page_pattern",
        ],
        reason="layout_selection_is_embedded_in_deck_blueprint",
    )

    tracer.begin(
        "visual_asset_scout",
        input_artifact_ids=[
            deck_blueprint_record.artifact_id,
            source_assets_record.artifact_id,
            evidence_record.artifact_id,
        ],
    )
    visual_asset_plan = build_visual_asset_plan(
        deck_blueprint,
        source_assets,
    )
    visual_asset_plan_validation_id = _validate_workspace_artifact(
        store,
        "visual_asset_plan",
        visual_asset_plan,
        suffix="deck",
    )
    visual_asset_plan_record = store.write_json(
        "agent_workspace/visual_asset_plan.json",
        visual_asset_plan,
        artifact_type="visual_asset_plan",
        created_by="visual_asset_scout",
        depends_on=[visual_asset_plan_validation_id],
    )
    tracer.complete(
        "visual_asset_scout",
        output_artifact_ids=[visual_asset_plan_record.artifact_id],
        output_consumed=True,
        affected_final_json=bool(
            visual_asset_plan.get("selected_assets")
            or visual_asset_plan.get("entity_visual_candidates")
        ),
        changed_fields=[
            "visual_asset_plan.selected_assets",
            "visual_asset_plan.source_asset_assessment",
            "visual_asset_plan.entity_visual_candidates",
            "visual_asset_plan.fallback_draw_plan",
        ],
    )

    tracer.begin(
        "title_refiner",
        input_artifact_ids=[
            deck_blueprint_record.artifact_id,
            evidence_record.artifact_id,
        ],
    )
    title_refine_ir = build_title_refine_ir(deck_blueprint)
    title_refine_validation_id = _validate_workspace_artifact(
        store,
        "title_refine_ir",
        title_refine_ir,
        suffix="deck",
    )
    title_refine_record = store.write_json(
        "agent_workspace/title_refine_ir.json",
        title_refine_ir,
        artifact_type="title_refine_ir",
        created_by="title_refiner",
        depends_on=[title_refine_validation_id],
    )
    deck_blueprint = apply_title_refinements(
        deck_blueprint,
        title_refine_ir,
    )
    deck_blueprint_record = store.write_json(
        "agent_workspace/deck_blueprint.json",
        deck_blueprint,
        artifact_type="deck_blueprint",
        created_by="title_refiner",
        depends_on=[
            title_refine_record.artifact_id,
            deck_blueprint_record.artifact_id,
        ],
    )
    tracer.complete(
        "title_refiner",
        output_artifact_ids=[
            title_refine_record.artifact_id,
            deck_blueprint_record.artifact_id,
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=[
            "slides[].title",
            "slides[].title_segments",
            "slides[].title_type",
            "slides[].title_problem_diagnosis",
        ],
        reason="recommended_titles_are_applied_to_the_canonical_blueprint",
    )

    tracer.begin(
        "page_visualization_planner",
        input_artifact_ids=[
            deck_blueprint_record.artifact_id,
            visual_asset_plan_record.artifact_id,
            title_refine_record.artifact_id,
        ],
    )
    page_visualization_plans = build_page_visualization_plans(
        deck_blueprint,
        visual_asset_plan,
    )
    page_visualization_record = store.write_json(
        "agent_workspace/page_visualization_plan.json",
        page_visualization_plans,
        artifact_type="page_visualization_plan",
        created_by="page_visualization_planner",
    )
    tracer.complete(
        "page_visualization_planner",
        output_artifact_ids=[page_visualization_record.artifact_id],
        output_consumed=True,
        affected_final_json=bool(
            page_visualization_plans.get("slides")
        ),
        changed_fields=[
            "slides[].page_pattern",
            "slides[].required_visual_layers",
            "slides[].must_show_numbers",
        ],
        reason=(
            "title_refine_ir_is_consumed_through_the_refined_blueprint"
        ),
    )
    coverage_report = validate_source_slide_coverage(
        content_ir,
        deck_blueprint,
    )
    store.write_json(
        "agent_workspace/source_coverage_validation.json",
        coverage_report,
        artifact_type="verification_report",
        created_by="source_coverage_verifier",
    )
    if not coverage_report["passed"]:
        raise RuntimeError(
            f"Source slide coverage failed: {coverage_report['issues']}"
        )

    slide_intent_ir = build_slide_intent_ir(deck_blueprint, template_package)
    slide_intent_record = store.write_json(
        "agent_workspace/slide_intent_ir.json",
        slide_intent_ir,
        artifact_type="slide_intent_ir",
        created_by="slide_brief",
    )

    tracer.begin(
        "component_assembly",
        input_artifact_ids=[
            slide_intent_record.artifact_id,
            page_visualization_record.artifact_id,
            visual_asset_plan_record.artifact_id,
        ],
    )
    slide_composition_ir = build_slide_composition_ir(
        slide_intent_ir,
        template_package,
    )
    component_ir = build_component_ir(
        slide_intent_ir,
        slide_composition_ir,
        content_ir,
        evidence_map,
        template_package,
        page_visualization_plans,
        source_assets,
    )
    slide_composition_record = store.write_json(
        "agent_workspace/slide_composition_ir.json",
        slide_composition_ir,
        artifact_type="slide_composition_ir",
        created_by="component_assembly",
    )
    component_record = store.write_json(
        "agent_workspace/component_ir.json",
        component_ir,
        artifact_type="component_ir",
        created_by="component_assembly",
    )
    tracer.complete(
        "component_assembly",
        output_artifact_ids=[
            slide_composition_record.artifact_id,
            component_record.artifact_id,
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=[
            "slides[].components",
            "slides[].connectors",
            "slides[].zones",
        ],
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

    tracer.begin(
        "slide_brief",
        input_artifact_ids=[
            deck_blueprint_record.artifact_id,
            evidence_record.artifact_id,
            page_visualization_record.artifact_id,
        ],
    )
    slide_briefs = build_slide_briefs(
        deck_blueprint,
        evidence_map,
        page_visualization_plans=page_visualization_plans,
    )

    slide_brief_records = []
    for brief in slide_briefs:
        validation_artifact_id = _validate_workspace_artifact(
            store,
            "slide_brief_ir",
            brief,
            suffix=brief["slide_id"],
        )
        brief_record = store.write_json(
            f"agent_workspace/slide_briefs/{brief['slide_id']}.json",
            brief,
            artifact_type="slide_brief_ir",
            created_by="slide_brief",
            depends_on=[validation_artifact_id],
        )
        slide_brief_records.append(brief_record)
    tracer.complete(
        "slide_brief",
        output_artifact_ids=[
            item.artifact_id for item in slide_brief_records
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=[
            "slide_briefs[].page_pattern",
            "slide_briefs[].required_visual_layers",
            "slide_briefs[].must_show_numbers",
            "slide_briefs[].forbidden_degradation",
        ],
    )

    tracer.begin(
        "visual_asset_director",
        input_artifact_ids=[
            *[item.artifact_id for item in slide_brief_records],
            source_assets_record.artifact_id,
            visual_asset_plan_record.artifact_id,
        ],
    )
    visual_asset_briefs, imagegen_action_manifest = build_visual_asset_briefs(
        slide_briefs=slide_briefs,
        template_package=template_package,
        run_context=run_context,
        source_assets=source_assets,
        visual_asset_plan=visual_asset_plan,
        store_run_dir=store.run_dir,
    )
    visual_asset_briefs_record = store.write_json(
        "agent_workspace/visual_asset_briefs.json",
        {"schema_version": "1.0.0", "slides": visual_asset_briefs},
        artifact_type="visual_asset_briefs",
        created_by="visual_asset_director",
    )
    imagegen_manifest_record = store.write_json(
        "agent_workspace/imagegen_action_manifest.json",
        imagegen_action_manifest,
        artifact_type="imagegen_action_manifest",
        created_by="visual_asset_director",
    )
    tracer.complete(
        "visual_asset_director",
        output_artifact_ids=[
            visual_asset_briefs_record.artifact_id,
            imagegen_manifest_record.artifact_id,
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=["slides[].visual_asset_refs"],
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

    tracer.begin(
        "page_quality_critic",
        input_artifact_ids=[
            *[item.artifact_id for item in slide_brief_records],
            slide_composition_record.artifact_id,
            component_record.artifact_id,
            visual_asset_briefs_record.artifact_id,
        ],
    )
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
    page_review_records = []
    for review in page_reviews:
        validation_artifact_id = _validate_workspace_artifact(
            store,
            "page_quality_review",
            review,
            suffix=review["slide_id"],
        )
        review_record = store.write_json(
            f"agent_workspace/page_reviews/{review['slide_id']}.json",
            review,
            artifact_type="page_quality_review",
            created_by="page_quality_critic",
            depends_on=[validation_artifact_id],
        )
        page_review_records.append(review_record)
    tracer.complete(
        "page_quality_critic",
        output_artifact_ids=[
            item.artifact_id for item in page_review_records
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=[
            "quality_gate.approved_for_s6",
            "quality_gate.repair_instructions",
        ],
    )

    blocking_reviews = [
        review for review in page_reviews if not review["approved_for_s6"]
    ]
    if blocking_reviews:
        raise RuntimeError(
            f"Page quality critic blocked rendering: {blocking_reviews}"
        )

    tracer.begin(
        "speaker_notes",
        input_artifact_ids=[
            *[item.artifact_id for item in slide_brief_records],
            evidence_record.artifact_id,
        ],
    )
    speaker_notes = [
        build_speaker_notes(brief, evidence_map) for brief in slide_briefs
    ]
    speaker_note_records = []
    for notes in speaker_notes:
        notes_record = store.write_json(
            f"agent_workspace/speaker_notes/{notes['slide_id']}.json",
            notes,
            artifact_type="speaker_notes_ir",
            created_by="speaker_notes",
        )
        speaker_note_records.append(notes_record)
    tracer.complete(
        "speaker_notes",
        output_artifact_ids=[
            item.artifact_id for item in speaker_note_records
        ],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=["slides[].speaker_notes"],
    )

    tracer.begin(
        "final_json_assembler",
        input_artifact_ids=[
            deck_blueprint_record.artifact_id,
            slide_composition_record.artifact_id,
            component_record.artifact_id,
            visual_asset_briefs_record.artifact_id,
            *[item.artifact_id for item in speaker_note_records],
        ],
    )
    final_deck_json = assemble_final_deck_json(
        run_context=run_context,
        company_ir=company_ir,
        output_profile=output_profile,
        deck_blueprint=deck_blueprint,
        component_ir=component_ir,
        evidence_map=evidence_map,
        slide_briefs=slide_briefs,
        speaker_notes=speaker_notes,
        visual_asset_briefs=visual_asset_briefs,
        template_package=template_package,
    )
    final_deck_record = store.write_json(
        "agent_workspace/final_deck_json.json",
        final_deck_json,
        artifact_type="final_deck_json",
        created_by="final_json_assembler",
        depends_on=["agent_workspace/component_ir.json"],
    )
    tracer.complete(
        "final_json_assembler",
        output_artifact_ids=[final_deck_record.artifact_id],
        output_consumed=True,
        affected_final_json=True,
        changed_fields=["final_deck_json"],
        reason="output_is_handed_off_to_render_pipeline",
    )

    runtime_trace = tracer.report()
    runtime_trace_validation_id = _validate_workspace_artifact(
        store,
        "expert_runtime_trace",
        runtime_trace,
        suffix="agent_workspace",
    )
    runtime_trace_record = store.write_json(
        "trace_logs/expert_runtime_trace.json",
        runtime_trace,
        artifact_type="expert_runtime_trace",
        created_by="agent_workspace",
        depends_on=[runtime_trace_validation_id],
    )
    skill_state = {
        "schema_version": "1.0.0",
        "run_id": run_context["run_id"],
        "derived_from_artifact_id": runtime_trace_record.artifact_id,
        "atomic_skills": derive_skill_state(runtime_trace),
    }
    store.write_json(
        "agent_workspace/skill_state.json",
        skill_state,
        artifact_type="skill_state",
        created_by="agent_workspace",
        depends_on=[runtime_trace_record.artifact_id],
    )

    return {
        "source_manifest": source_manifest,
        "source_assets": source_assets,
        "content_ir": content_ir,
        "evidence_map": evidence_map,
        "fact_table": fact_table,
        "deck_blueprint": deck_blueprint,
        "visual_asset_plan": visual_asset_plan,
        "title_refine_ir": title_refine_ir,
        "page_visualization_plans": page_visualization_plans,
        "coverage_report": coverage_report,
        "slide_intent_ir": slide_intent_ir,
        "slide_composition_ir": slide_composition_ir,
        "component_ir": component_ir,
        "slide_briefs": slide_briefs,
        "page_reviews": page_reviews,
        "visual_asset_briefs": visual_asset_briefs,
        "imagegen_action_manifest": imagegen_action_manifest,
        "speaker_notes": speaker_notes,
        "final_deck_json": final_deck_json,
        "expert_runtime_trace": runtime_trace,
        "skill_state": skill_state,
    }
