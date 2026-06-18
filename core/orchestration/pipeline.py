from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from core.ingestion.readers import read_input
from core.ir.validators import assert_valid, validate_ir
from core.orchestration.agent_workspace import run_agent_workspace
from core.orchestration.env_loader import load_dotenv
from core.orchestration.image_generation_executor import (
    apply_execution_results,
    execute_image_action_manifest,
)
from core.orchestration.render_pipeline import render_from_final_deck_json
from core.orchestration.runtime_trace import (
    derive_skill_state,
    merge_render_runtime_trace,
)
from core.orchestration.visual_asset_director import (
    detect_agent_platform,
    resolve_image_generation,
)
from core.storage import LocalFsArtifactStore
from core.templates import (
    load_industry_recipe_sets,
    load_page_pattern_registry,
    load_template_package,
)
from core.verifier.company_lock_verifier import validate_company_lock
from core.verifier.delivery_quality_benchmark import (
    build_delivery_quality_benchmark,
)
from skills.ppt_json_authoring.prompts_runtime import (
    audit_prompt_coverage,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = ROOT / "tests/fixtures/golden_cases/method_to_implementation/input_content.md"


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return data


def write_validation(store: LocalFsArtifactStore, schema_name: str, document: dict[str, Any]) -> None:
    report = validate_ir(schema_name, document)
    store.write_json(
        f"trace_logs/validator_logs/{schema_name}.validation.json",
        report,
        artifact_type="json_validation_report",
        created_by="json_quality_gate",
    )
    assert_valid(schema_name, document)


def load_output_profile(output_mode: str, delivery_targets: list[str]) -> dict[str, Any]:
    profile_name = "beautiful_html" if output_mode == "beautiful_html" else "practical_pptx"
    profile = load_json(ROOT / f"config/output_profiles/{profile_name}.json")
    targets = delivery_targets or ["html"]
    if output_mode == "practical_pptx" and "pptx" not in targets:
        targets.append("pptx")
    if "html" not in targets:
        targets.insert(0, "html")
    profile["requested_delivery_targets"] = targets
    profile.setdefault("default_delivery", "html")
    profile.setdefault("allowed_delivery_targets", ["html", "pptx", "pdf"])
    profile.setdefault("delivery_policy", {})
    return profile


def run_pipeline(
    input_path: Path,
    output_mode: str = "beautiful_html",
    company_id: str = "saic_volkswagen",
    delivery_targets: list[str] | None = None,
    runtime_env: str = "local_agent",
    force_fallback: bool = False,
    template_id: str | None = None,
    style_request: str | None = None,
    adherence_mode: str = "adaptive",
    agent_platform: str | None = None,
    codex_image_mode: str = "auto",
    supporting_inputs: list[Path] | None = None,
) -> dict[str, Any]:
    env_report = load_dotenv(ROOT)
    run_id = f"run-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"
    store = LocalFsArtifactStore(ROOT / "outputs", run_id=run_id, workspace_id="local-workspace")
    company_ir = load_json(ROOT / f"config/company/{company_id}.company_ir.json")
    brand_chrome_ir = load_json(ROOT / "config/company/default.brand_chrome_ir.json")
    output_profile = load_output_profile(output_mode, list(delivery_targets or ["html"]))
    template_package = load_template_package(
        template_id,
        style_request=style_request,
        adherence_mode=adherence_mode,
    )
    source = read_input(input_path)
    source["supporting_files"] = [
        {
            "source_name": path.name,
            "source_type": path.suffix.lower().lstrip("."),
            "source_path": str(path.resolve()),
        }
        for path in (supporting_inputs or [])
    ]
    agent_info = detect_agent_platform(agent_platform)
    image_selection = resolve_image_generation(
        agent_info,
        codex_image_mode,
    )
    resolved_image_mode = image_selection["mode"]
    image_provider = image_selection["provider"]
    image_available = image_selection["available"]
    image_setup_required = image_selection["setup_required"]
    image_setup_request = image_selection["setup_request"]

    run_context = {
        "schema_version": "1.0.0",
        "run_id": store.run_id,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "runtime_env": runtime_env,
        "input": {"path": str(input_path), "source_type": source["source_type"]},
        "supporting_inputs": [
            str(path.resolve()) for path in (supporting_inputs or [])
        ],
        "company_id": company_id,
        "output_mode": output_mode,
        "requested_delivery_targets": output_profile["requested_delivery_targets"],
        "skill": "ppt-json-authoring",
        "baseline_template_id": "baseline_default",
        "template_selection": {
            "requested_style": style_request,
            "template_id": template_package["template_id"],
            "template_name": template_package["template_name"],
            "layout_family": template_package["layout_family"],
            "adherence_mode": adherence_mode,
        },
        "agent_platform": agent_info,
        "image_generation": {
            "mode": resolved_image_mode,
            "available": image_available,
            "provider": image_provider,
            "policy": "content_area_assets_only",
            "setup_required": image_setup_required,
        },
        "user_interaction": {
            "image_setup_request": image_setup_request,
        },
        "codex_image_generation": {
            "mode": resolved_image_mode,
            "available": agent_info["imagegen_available"],
            "policy": "content_area_assets_only",
        },
        "artifact_store": {
            "provider": "local_fs",
            "workspace_id": store.workspace_id,
            "run_artifact_prefix": str(store.run_dir),
            "reuse_policy": "reuse_unchanged_artifacts_by_hash",
        },
        "orchestration_mode": "agent_workspace",
        "force_fallback": force_fallback,
    }

    store.write_json("run_context.json", run_context, artifact_type="run_context", created_by="orchestrator")
    prompt_coverage_report = audit_prompt_coverage()
    store.write_json(
        "trace_logs/prompt_coverage_report.json",
        prompt_coverage_report,
        artifact_type="verification_report",
        created_by="prompt_registry_auditor",
    )
    if not prompt_coverage_report["passed"]:
        raise RuntimeError(
            f"Prompt coverage audit failed: {prompt_coverage_report['issues']}"
        )
    store.write_json("trace_logs/env_report.json", env_report, artifact_type="env_report", created_by="orchestrator")
    store.write_json("company_ir.json", company_ir, artifact_type="company_ir", created_by="orchestrator")
    store.write_json("brand_chrome_ir.json", brand_chrome_ir, artifact_type="brand_chrome_ir", created_by="orchestrator")
    store.write_json("output_profile.json", output_profile, artifact_type="output_profile", created_by="orchestrator")
    store.write_json("template_package.json", template_package, artifact_type="template_capability_manifest", created_by="template_resolver")
    page_pattern_registry = load_page_pattern_registry()
    write_validation(
        store,
        "page_pattern_registry",
        page_pattern_registry,
    )
    store.write_json(
        "page_pattern_registry.json",
        page_pattern_registry,
        artifact_type="page_pattern_recipe_registry",
        created_by="template_resolver",
    )
    industry_recipe_sets = load_industry_recipe_sets()
    write_validation(
        store,
        "industry_recipe_sets",
        industry_recipe_sets,
    )
    store.write_json(
        "industry_recipe_sets.json",
        industry_recipe_sets,
        artifact_type="industry_recipe_registry",
        created_by="template_resolver",
    )
    store.write_json(
        "registered_layouts.json",
        {"schema_version": "1.0.0", "layouts": template_package["registered_layouts"]},
        artifact_type="registered_layouts",
        created_by="template_analyzer",
    )
    store.write_json(
        "topology_recipes.json",
        {"schema_version": "1.0.0", "recipes": template_package["topology_recipes"]},
        artifact_type="topology_composition_grammar",
        created_by="template_analyzer",
    )

    for schema_name, document in [
        ("company_ir", company_ir),
        ("brand_chrome_ir", brand_chrome_ir),
    ]:
        write_validation(store, schema_name, document)

    chrome_issues = validate_company_lock(company_ir, brand_chrome_ir)
    if chrome_issues:
        store.write_json(
            "renderer/verification_report.company_lock.json",
            {"schema_version": "1.0.0", "passed": False, "issues": chrome_issues},
            artifact_type="verification_report",
            created_by="company_lock_verifier",
        )
        raise RuntimeError(f"Company lock failed: {chrome_issues}")

    workspace = run_agent_workspace(
        source=source,
        run_context=run_context,
        company_ir=company_ir,
        output_profile=output_profile,
        template_package=template_package,
        store=store,
    )
    image_execution_report = {
        "schema_version": "1.0.0",
        "provider": image_provider,
        "passed": True,
        "results": [],
    }
    action_manifest = workspace.get("imagegen_action_manifest", {})
    if image_provider == "aihubmix" and action_manifest.get("actions"):
        image_execution_report = execute_image_action_manifest(action_manifest)
        store.write_json(
            "agent_workspace/image_generation_execution_report.json",
            image_execution_report,
            artifact_type="image_generation_execution_report",
            created_by="aihubmix_image_executor",
        )
        apply_execution_results(
            workspace["final_deck_json"],
            image_execution_report,
        )
        apply_execution_results(
            {"slides": workspace["visual_asset_briefs"]},
            image_execution_report,
        )
        store.write_json(
            "agent_workspace/imagegen_action_manifest.json",
            action_manifest,
            artifact_type="imagegen_action_manifest",
            created_by="aihubmix_image_executor",
        )
        store.write_json(
            "agent_workspace/final_deck_json.json",
            workspace["final_deck_json"],
            artifact_type="final_deck_json",
            created_by="aihubmix_image_executor",
        )
        store.write_json(
            "agent_workspace/visual_asset_briefs.json",
            {
                "schema_version": "1.0.0",
                "slides": workspace["visual_asset_briefs"],
            },
            artifact_type="visual_asset_briefs",
            created_by="aihubmix_image_executor",
        )
        for result in image_execution_report["results"]:
            if result.get("status") == "completed":
                path = Path(result["path"])
                store.register_file(
                    str(path.relative_to(store.run_dir)).replace("\\", "/"),
                    artifact_type="generated_image",
                    created_by="aihubmix_image_executor",
                )
        if not image_execution_report["passed"]:
            raise RuntimeError(
                "AiHubMix image generation failed; see "
                "agent_workspace/image_generation_execution_report.json"
            )
    write_validation(store, "final_deck_json", workspace["final_deck_json"])

    rendered = render_from_final_deck_json(
        final_deck_json=workspace["final_deck_json"],
        company_ir=company_ir,
        brand_chrome_ir=brand_chrome_ir,
        output_profile=output_profile,
        store=store,
    )
    final_runtime_trace = merge_render_runtime_trace(
        workspace["expert_runtime_trace"],
        rendered["repair_audit"],
    )
    write_validation(
        store,
        "expert_runtime_trace",
        final_runtime_trace,
    )
    final_trace_record = store.write_json(
        "trace_logs/expert_runtime_trace.json",
        final_runtime_trace,
        artifact_type="expert_runtime_trace",
        created_by="render_pipeline",
    )
    store.write_json(
        "agent_workspace/skill_state.json",
        {
            "schema_version": "1.0.0",
            "run_id": store.run_id,
            "derived_from_artifact_id": final_trace_record.artifact_id,
            "atomic_skills": derive_skill_state(final_runtime_trace),
        },
        artifact_type="skill_state",
        created_by="render_pipeline",
        depends_on=[final_trace_record.artifact_id],
    )
    store.write_json(
        "agent_workspace/final_deck_json.json",
        rendered["final_deck_json"],
        artifact_type="final_deck_json",
        created_by="repair_loop_finalizer",
    )
    write_validation(
        store,
        "final_deck_json",
        rendered["final_deck_json"],
    )
    write_validation(store, "layout_ir", rendered["layout_ir"])
    write_validation(store, "verification_report", rendered["verification_report"])
    write_validation(store, "repair_audit", rendered["repair_audit"])
    write_validation(
        store,
        "page_quality_report",
        rendered["page_quality_report"],
    )
    write_validation(store, "render_cache_manifest", rendered["render_cache_manifest"])
    delivery_benchmark = build_delivery_quality_benchmark(
        final_deck_json=rendered["final_deck_json"],
        layout_ir=rendered["layout_ir"],
        page_quality_report=rendered["page_quality_report"],
        delivery_dir=store.run_dir / "delivery",
        requested_targets=output_profile[
            "requested_delivery_targets"
        ],
        pptx_structure_report=rendered["pptx_structure_report"],
    )
    store.write_json(
        "renderer/delivery_quality_benchmark.json",
        delivery_benchmark,
        artifact_type="delivery_quality_benchmark",
        created_by="quality_benchmark",
    )
    write_validation(
        store,
        "delivery_quality_benchmark",
        delivery_benchmark,
    )
    if not delivery_benchmark["passed"]:
        raise RuntimeError(
            "Delivery quality benchmark failed; see "
            "renderer/delivery_quality_benchmark.json"
        )

    cost_report = {
        "schema_version": "1.0.0",
        "run_id": store.run_id,
        "model_calls": [
            {
                "provider": item.get("provider"),
                "operation": item.get("operation"),
                "model": item.get("model"),
                "size": item.get("size"),
                "quality": item.get("quality"),
                "status": item.get("status"),
            }
            for item in image_execution_report.get("results", [])
            if item.get("provider") == "aihubmix"
        ],
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "estimated_cost": None,
        "notes": (
            "agent_workspace deterministic authoring"
            if not image_execution_report["results"]
            else "deterministic authoring plus AiHubMix image generation"
        ),
    }
    store.write_json("cost_report.json", cost_report, artifact_type="cost_report", created_by="orchestrator")

    delivery_dir = store.run_dir / "delivery"
    return {
        "run_id": store.run_id,
        "run_dir": str(store.run_dir),
        "delivery_dir": str(delivery_dir),
        "html": str(delivery_dir / "index.html"),
        "pptx": str(delivery_dir / "deck.pptx") if (delivery_dir / "deck.pptx").exists() else None,
        "pdf": str(delivery_dir / "export.pdf") if (delivery_dir / "export.pdf").exists() else None,
        "orchestration_mode": "agent_workspace",
        "model_call_count": len(
            [
                item
                for item in image_execution_report.get("results", [])
                if item.get("provider") == "aihubmix"
            ]
        ),
        "verification_passed": rendered["verification_report"]["passed"],
        "pptx_structure_passed": rendered["pptx_structure_report"]["passed"] if rendered["pptx_structure_report"] else None,
        "slide_count": len(rendered["layout_ir"]["slides"]),
        "default_delivery": "html",
        "requested_delivery_targets": output_profile["requested_delivery_targets"],
        "template_id": template_package["template_id"],
        "layout_family": template_package["layout_family"],
        "adherence_mode": adherence_mode,
        "agent_platform": agent_info["platform"],
        "codex_image_mode": resolved_image_mode,
        "image_provider": image_provider,
        "image_generation_available": image_available,
        "image_setup_required": image_setup_required,
        "image_setup_request": image_setup_request,
        "imagegen_action_manifest": str(
            store.run_dir / "agent_workspace/imagegen_action_manifest.json"
        ),
        "pending_imagegen_actions": len(
            [
                action
                for action in workspace.get(
                    "imagegen_action_manifest", {}
                ).get("actions", [])
                if action.get("status", "").startswith("pending")
            ]
        ),
        "generated_image_count": len(
            [
                item
                for item in image_execution_report.get("results", [])
                if item.get("status") == "completed"
            ]
        ),
        "repair_attempt_count": len(
            rendered["repair_audit"].get("attempts", [])
        ),
        "quality_final_decision": rendered["repair_audit"].get(
            "final_decision"
        ),
        "delivery_quality_score": delivery_benchmark[
            "visual_baseline"
        ]["aesthetic_score_100"],
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the cloud-ready PPT JSON authoring pipeline.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument(
        "--supporting-input",
        action="append",
        type=Path,
        default=None,
        help="Supporting DOCX or asset source; may be repeated.",
    )
    parser.add_argument("--output-mode", choices=["beautiful_html", "practical_pptx"], default="beautiful_html")
    parser.add_argument("--company-id", default="saic_volkswagen")
    parser.add_argument("--runtime-env", choices=["local_agent", "cloud_agent"], default="local_agent")
    parser.add_argument("--delivery-target", action="append", choices=["html", "pptx", "pdf"], default=None)
    parser.add_argument("--force-fallback", action="store_true", help="Compatibility flag; deterministic agent workspace is always local by default.")
    parser.add_argument("--template-id", default=None)
    parser.add_argument("--style-request", default=None)
    parser.add_argument("--adherence-mode", choices=["strict", "adaptive", "inspired"], default="adaptive")
    parser.add_argument("--agent-platform", choices=["codex", "generic"], default=None)
    parser.add_argument(
        "--image-mode",
        "--codex-image-mode",
        dest="codex_image_mode",
        choices=["auto", "off", "offer", "on"],
        default="auto",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    result = run_pipeline(
        args.input,
        output_mode=args.output_mode,
        company_id=args.company_id,
        delivery_targets=args.delivery_target,
        runtime_env=args.runtime_env,
        force_fallback=args.force_fallback,
        template_id=args.template_id,
        style_request=args.style_request,
        adherence_mode=args.adherence_mode,
        agent_platform=args.agent_platform,
        codex_image_mode=args.codex_image_mode,
        supporting_inputs=args.supporting_input,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
