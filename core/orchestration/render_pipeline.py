from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from core.compilers.html_renderer import render_html
from core.compilers.pdf_exporter import export_html_to_pdf
from core.solvers.layout_solver import solve_deck_layout
from core.storage import LocalFsArtifactStore
from core.verifier.bbox_verifier import verify_layout
from core.verifier.pptx_structure_verifier import verify_pptx_structure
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
    layout_ir = solve_deck_layout(final_deck_json, company_ir, brand_chrome_ir)
    layout_record = store.write_json("renderer/layout_ir.json", layout_ir, artifact_type="layout_ir", created_by="layout_solver")
    verification_report = verify_layout(layout_ir)
    chrome_issues = validate_rendered_chrome(layout_ir, company_ir, brand_chrome_ir)
    verification_report["issues"].extend(chrome_issues)
    verification_report["passed"] = not any(
        issue["severity"] == "error" for issue in verification_report["issues"]
    )
    verification_report.setdefault("metrics", {})["standard_chrome_passed"] = not chrome_issues
    store.write_json("renderer/verification_report.json", verification_report, artifact_type="verification_report", created_by="verifier")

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
        export_html_to_pdf(store.run_dir / "renderer/index.html", pdf_path)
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
    }
