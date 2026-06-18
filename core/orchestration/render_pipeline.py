from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from core.compilers.html_renderer import render_html
from core.compilers.pdf_exporter import export_html_to_pdf
from core.orchestration.repair_engine import (
    apply_repair_plan,
    artifact_hash,
)
from core.solvers.layout_solver import solve_deck_layout
from core.storage import LocalFsArtifactStore
from core.verifier.bbox_verifier import verify_layout
from core.verifier.pptx_structure_verifier import verify_pptx_structure
from core.verifier.page_quality_verifier import (
    build_layout_repair_plan,
    verify_page_quality,
)
from core.verifier.rendered_chrome_verifier import validate_rendered_chrome


ROOT = Path(__file__).resolve().parents[2]


def _prepare_generated_assets(
    final_deck_json: dict[str, Any],
    store: LocalFsArtifactStore,
) -> None:
    delivery_assets = store.run_dir / "delivery" / "assets"
    for slide in final_deck_json.get("slides", []):
        for asset in slide.get("visual_asset_refs", []):
            resolved = asset.get("resolved_path")
            if asset.get("status") != "completed" or not resolved:
                continue
            source = Path(resolved)
            if not source.exists():
                continue
            delivery_assets.mkdir(parents=True, exist_ok=True)
            target = delivery_assets / source.name
            shutil.copy2(source, target)
            asset["delivery_path"] = f"assets/{source.name}"


def _compile_pptx(layout_path: Path, output_path: Path) -> None:
    compiler = ROOT / "core/compilers/pptx_compiler.js"
    subprocess.run(
        ["node", str(compiler), str(layout_path), str(output_path)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def render_from_final_deck_json(
    *,
    final_deck_json: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    output_profile: dict[str, Any],
    store: LocalFsArtifactStore,
) -> dict[str, Any]:
    requested_targets = set(output_profile.get("requested_delivery_targets") or ["html"])
    _prepare_generated_assets(final_deck_json, store)
    quality_policy = output_profile.get("quality_policy", {})
    max_repair_attempts = max(
        0,
        min(
            4,
            int(quality_policy.get("max_repair_attempts", 2)),
        ),
    )
    current_deck = json.loads(
        json.dumps(final_deck_json, ensure_ascii=False)
    )
    first_pass_report: dict[str, Any] | None = None
    page_quality_report: dict[str, Any] = {}
    layout_ir: dict[str, Any] = {}
    verification_report: dict[str, Any] = {}
    repair_plan: dict[str, Any] = {
        "schema_version": "1.0.0",
        "repair_decision": "no_repair_needed",
        "repair_actions": [],
        "post_repair_validation_required": [],
    }
    applied_actions: list[dict[str, Any]] = []
    attempts: list[dict[str, Any]] = []
    human_review_required = False

    for pass_index in range(max_repair_attempts + 1):
        pass_number = pass_index + 1
        layout_ir = solve_deck_layout(
            current_deck,
            company_ir,
            brand_chrome_ir,
        )
        verification_report = verify_layout(layout_ir)
        chrome_issues = validate_rendered_chrome(
            layout_ir,
            company_ir,
            brand_chrome_ir,
        )
        verification_report["issues"].extend(chrome_issues)
        verification_report["passed"] = not any(
            issue["severity"] == "error"
            for issue in verification_report["issues"]
        )
        verification_report.setdefault("metrics", {})[
            "standard_chrome_passed"
        ] = not chrome_issues
        page_quality_report = verify_page_quality(
            current_deck,
            layout_ir,
            verification_report,
        )
        page_quality_report["pass_number"] = pass_number
        store.write_json(
            f"renderer/layout_ir.pass-{pass_number}.json",
            layout_ir,
            artifact_type="layout_ir",
            created_by="layout_solver",
        )
        store.write_json(
            f"renderer/verification_report.pass-{pass_number}.json",
            verification_report,
            artifact_type="verification_report",
            created_by="verifier",
        )
        store.write_json(
            f"renderer/page_quality_review.pass-{pass_number}.json",
            page_quality_report,
            artifact_type="page_quality_review",
            created_by=(
                "page_quality_critic"
                if pass_index == 0
                else "page_quality_critic_second_pass"
            ),
        )
        if pass_index == 0:
            first_pass_report = page_quality_report
            store.write_json(
                "renderer/page_quality_review.json",
                page_quality_report,
                artifact_type="page_quality_review",
                created_by="page_quality_critic",
            )
        elif pass_index == 1:
            store.write_json(
                "renderer/page_quality_review.second_pass.json",
                page_quality_report,
                artifact_type="page_quality_review",
                created_by="page_quality_critic_second_pass",
            )
        if page_quality_report["passed"]:
            break

        repair_plan = build_layout_repair_plan(page_quality_report)
        store.write_json(
            f"renderer/layout_repair.attempt-{pass_number}.json",
            repair_plan,
            artifact_type="layout_repair",
            created_by="repair_planner",
        )
        if pass_index >= max_repair_attempts:
            human_review_required = True
            break

        deck_hash_before = artifact_hash(current_deck)
        repaired_deck, attempt_actions = apply_repair_plan(
            current_deck,
            repair_plan,
        )
        deck_hash_after = artifact_hash(repaired_deck)
        applied_actions.extend(attempt_actions)
        attempts.append(
            {
                "attempt": pass_number,
                "failed_slide_ids": [
                    item["slide_id"]
                    for item in page_quality_report.get("pages", [])
                    if not item.get("passed")
                ],
                "repair_actions": attempt_actions,
                "artifact_hash_before": deck_hash_before,
                "artifact_hash_after": deck_hash_after,
                "changed": deck_hash_before != deck_hash_after,
            }
        )
        if (
            deck_hash_before == deck_hash_after
            or any(
                item.get("status") == "human_review_required"
                for item in attempt_actions
            )
        ):
            human_review_required = True
            break
        current_deck = repaired_deck

    if not page_quality_report.get("passed"):
        human_review_required = True
        page_quality_report["decision"] = "human_review_required"
        page_quality_report["rerun_required"] = False
        for page in page_quality_report.get("pages", []):
            if not page.get("passed"):
                page["decision"] = "human_review_required"

    final_deck_json.clear()
    final_deck_json.update(current_deck)
    repaired_deck_record = store.write_json(
        "renderer/final_deck_json.repaired.json",
        final_deck_json,
        artifact_type="final_deck_json",
        created_by="layout_repair",
    )
    layout_record = store.write_json(
        "renderer/layout_ir.json",
        layout_ir,
        artifact_type="layout_ir",
        created_by="layout_solver",
        depends_on=[repaired_deck_record.artifact_id],
    )
    store.write_json(
        "renderer/verification_report.json",
        verification_report,
        artifact_type="verification_report",
        created_by="verifier",
        depends_on=[layout_record.artifact_id],
    )
    store.write_json(
        "renderer/page_quality_review.final.json",
        page_quality_report,
        artifact_type="page_quality_review",
        created_by=(
            "page_quality_critic_second_pass"
            if attempts
            else "page_quality_critic"
        ),
        depends_on=[layout_record.artifact_id],
    )
    store.write_json(
        "renderer/layout_repair.json",
        repair_plan,
        artifact_type="layout_repair",
        created_by="layout_repair",
    )
    first_pass_issues = [
        failure
        for page in (first_pass_report or {}).get("pages", [])
        for failure in page.get("hard_failures", [])
    ]
    remaining_issues = [
        failure
        for page in page_quality_report.get("pages", [])
        for failure in page.get("hard_failures", [])
    ]
    repair_audit = {
        "schema_version": "1.0.0",
        "max_repair_attempts": max_repair_attempts,
        "first_pass_issues": first_pass_issues,
        "repair_actions_applied": applied_actions,
        "second_pass_remaining_issues": remaining_issues,
        "artifact_hashes_before_after": [
            {
                "attempt": item["attempt"],
                "before": item["artifact_hash_before"],
                "after": item["artifact_hash_after"],
            }
            for item in attempts
        ],
        "attempts": attempts,
        "final_decision": (
            "human_review_required"
            if human_review_required
            else "approve"
        ),
        "first_pass_report_hash": (
            artifact_hash(first_pass_report)
            if first_pass_report
            else None
        ),
        "final_report_hash": artifact_hash(page_quality_report),
        "final_deck_hash": artifact_hash(current_deck),
        "final_layout_hash": artifact_hash(layout_ir),
    }
    store.write_json(
        "renderer/repair_audit.json",
        repair_audit,
        artifact_type="repair_audit",
        created_by="render_pipeline",
    )
    if human_review_required:
        raise RuntimeError(
            "Page quality repair loop reached its limit; "
            "human_review_required. See renderer/repair_audit.json."
        )

    html_text = render_html(layout_ir)
    html_record = store.write_text(
        "renderer/index.html",
        html_text,
        artifact_type="html",
        created_by="html_renderer",
        depends_on=[layout_record.artifact_id],
        visibility="delivery",
        delivery="html" in requested_targets,
    )
    delivery_dir = store.run_dir / "delivery"
    delivery_dir.mkdir(parents=True, exist_ok=True)
    delivery_html = delivery_dir / "index.html"
    delivery_html.write_text(html_text, encoding="utf-8")
    delivery_html_record = store.register_file(
        "delivery/index.html",
        artifact_type="html",
        created_by="delivery_layer",
        depends_on=[html_record.artifact_id],
        visibility="delivery",
        delivery=True,
    )

    rendered_outputs = [
        {
            "target": "html",
            "artifact_id": delivery_html_record.artifact_id,
            "logical_path": "delivery/index.html",
            "generated_for": "delivery",
            "deliver_to_user": True,
            "source_hash": layout_record.content_hash,
        }
    ]

    pptx_structure_report = None
    if "pptx" in requested_targets:
        pptx_path = store.run_dir / "renderer/deck.pptx"
        _compile_pptx(store.run_dir / "renderer/layout_ir.json", pptx_path)
        pptx_record = store.register_file(
            "renderer/deck.pptx",
            artifact_type="pptx",
            created_by="pptx_compiler",
            depends_on=[layout_record.artifact_id],
            visibility="delivery",
            delivery=True,
        )
        delivery_pptx = delivery_dir / "deck.pptx"
        shutil.copy2(pptx_path, delivery_pptx)
        delivery_pptx_record = store.register_file(
            "delivery/deck.pptx",
            artifact_type="pptx",
            created_by="delivery_layer",
            depends_on=[pptx_record.artifact_id],
            visibility="delivery",
            delivery=True,
        )
        pptx_structure_report = verify_pptx_structure(delivery_pptx)
        store.write_json("renderer/pptx_structure_verification.json", pptx_structure_report, artifact_type="pptx_structure_report", created_by="pptx_structure_verifier")
        rendered_outputs.append(
            {
                "target": "pptx",
                "artifact_id": delivery_pptx_record.artifact_id,
                "logical_path": "delivery/deck.pptx",
                "generated_for": "delivery",
                "deliver_to_user": True,
                "source_hash": layout_record.content_hash,
            }
        )

    if "pdf" in requested_targets:
        pdf_path = store.run_dir / "renderer/export.pdf"
        export_html_to_pdf(delivery_html, pdf_path)
        pdf_record = store.register_file(
            "renderer/export.pdf",
            artifact_type="pdf",
            created_by="pdf_exporter",
            depends_on=[html_record.artifact_id],
            visibility="delivery",
            delivery=True,
        )
        delivery_pdf = delivery_dir / "export.pdf"
        shutil.copy2(pdf_path, delivery_pdf)
        delivery_pdf_record = store.register_file(
            "delivery/export.pdf",
            artifact_type="pdf",
            created_by="delivery_layer",
            depends_on=[pdf_record.artifact_id],
            visibility="delivery",
            delivery=True,
        )
        rendered_outputs.append(
            {
                "target": "pdf",
                "artifact_id": delivery_pdf_record.artifact_id,
                "logical_path": "delivery/export.pdf",
                "generated_for": "delivery",
                "deliver_to_user": True,
                "source_hash": layout_record.content_hash,
            }
        )

    render_cache_manifest = {
        "schema_version": "1.0.0",
        "run_id": store.run_id,
        "default_delivery": ["html"],
        "rendered_outputs": rendered_outputs,
    }
    store.write_json("render_cache_manifest.json", render_cache_manifest, artifact_type="render_cache_manifest", created_by="render_pipeline")

    return {
        "layout_ir": layout_ir,
        "verification_report": verification_report,
        "render_cache_manifest": render_cache_manifest,
        "pptx_structure_report": pptx_structure_report,
        "page_quality_report": page_quality_report,
        "repair_audit": repair_audit,
        "final_deck_json": final_deck_json,
    }
