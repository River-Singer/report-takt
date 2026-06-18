from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _average(values: list[float]) -> float:
    return round(sum(values) / len(values), 2) if values else 0.0


def build_delivery_quality_benchmark(
    *,
    final_deck_json: dict[str, Any],
    layout_ir: dict[str, Any],
    page_quality_report: dict[str, Any],
    delivery_dir: Path,
    requested_targets: list[str],
    pptx_structure_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    deck_slides = final_deck_json.get("slides", [])
    layout_slides = layout_ir.get("slides", [])
    deck_ids = [item.get("slide_id") for item in deck_slides]
    layout_ids = [item.get("slide_id") for item in layout_slides]
    if deck_ids != layout_ids:
        issues.append(
            {
                "severity": "error",
                "code": "DELIVERY_SLIDE_ORDER_MISMATCH",
                "deck_slide_ids": deck_ids,
                "layout_slide_ids": layout_ids,
            }
        )
    if len(deck_ids) != len(set(deck_ids)):
        issues.append(
            {
                "severity": "error",
                "code": "DELIVERY_DUPLICATE_SLIDE_ID",
            }
        )

    target_checks: dict[str, dict[str, Any]] = {}
    html_path = delivery_dir / "index.html"
    html_text = (
        html_path.read_text(encoding="utf-8")
        if html_path.exists()
        else ""
    )
    html_slide_count = len(
        re.findall(r'class=["\']slide["\']', html_text)
    )
    target_checks["html"] = {
        "requested": "html" in requested_targets,
        "exists": html_path.exists(),
        "slide_count": html_slide_count,
        "passed": (
            html_path.exists()
            and html_slide_count == len(deck_slides)
        ),
    }
    local_asset_refs = [
        item
        for item in re.findall(
            r'<img[^>]+src=["\']([^"\']+)["\']',
            html_text,
            flags=re.IGNORECASE,
        )
        if not item.startswith(("http://", "https://", "data:"))
    ]
    missing_local_assets = [
        item
        for item in local_asset_refs
        if not (delivery_dir / item).exists()
    ]
    if missing_local_assets:
        issues.append(
            {
                "severity": "error",
                "code": "HTML_LOCAL_ASSET_MISSING",
                "asset_refs": missing_local_assets,
            }
        )

    pptx_path = delivery_dir / "deck.pptx"
    target_checks["pptx"] = {
        "requested": "pptx" in requested_targets,
        "exists": pptx_path.exists(),
        "structure_passed": (
            pptx_structure_report.get("passed")
            if pptx_structure_report
            else None
        ),
        "passed": (
            "pptx" not in requested_targets
            or (
                pptx_path.exists()
                and bool(
                    pptx_structure_report
                    and pptx_structure_report.get("passed")
                )
            )
        ),
    }

    pdf_path = delivery_dir / "export.pdf"
    pdf_header_ok = False
    if pdf_path.exists():
        with pdf_path.open("rb") as handle:
            pdf_header_ok = handle.read(5) == b"%PDF-"
    target_checks["pdf"] = {
        "requested": "pdf" in requested_targets,
        "exists": pdf_path.exists(),
        "header_valid": pdf_header_ok,
        "passed": (
            "pdf" not in requested_targets
            or (pdf_path.exists() and pdf_header_ok)
        ),
    }
    for target, check in target_checks.items():
        if check["requested"] and not check["passed"]:
            issues.append(
                {
                    "severity": "error",
                    "code": f"{target.upper()}_DELIVERY_BASELINE_FAILED",
                }
            )

    rights_checks = []
    for slide in deck_slides:
        for asset in slide.get("visual_asset_refs", []):
            if asset.get("status") not in {"completed", "generated"}:
                continue
            check = {
                "slide_id": slide.get("slide_id"),
                "asset_id": asset.get("asset_id"),
                "rights_status": asset.get("rights_status"),
                "rights_basis": asset.get("rights_basis"),
                "passed": bool(
                    asset.get("rights_status")
                    and asset.get("rights_basis")
                ),
            }
            rights_checks.append(check)
            if not check["passed"]:
                issues.append(
                    {
                        "severity": "error",
                        "code": "ASSET_RIGHTS_METADATA_MISSING",
                        "slide_id": slide.get("slide_id"),
                        "asset_id": asset.get("asset_id"),
                    }
                )

    page_scores = page_quality_report.get("pages", [])
    aesthetic_score = _average(
        [
            _average(
                [
                    float(page.get("scores", {}).get(key, 0))
                    for key in (
                        "title_quality_score",
                        "visual_richness_score",
                        "readability_score",
                        "executive_clarity_score",
                        "composition_complexity_score",
                    )
                ]
            )
            * 20
            for page in page_scores
        ]
    )
    pattern_ids = sorted(
        {
            str(slide.get("page_pattern"))
            for slide in deck_slides
            if slide.get("page_pattern")
        }
    )
    report = {
        "schema_version": "1.0.0",
        "passed": (
            not any(item["severity"] == "error" for item in issues)
            and bool(page_quality_report.get("passed"))
        ),
        "issues": issues,
        "structural_baseline": {
            "deck_slide_count": len(deck_slides),
            "layout_slide_count": len(layout_slides),
            "slide_ids_unique": len(deck_ids) == len(set(deck_ids)),
            "slide_order_matched": deck_ids == layout_ids,
        },
        "delivery_target_checks": target_checks,
        "asset_resolution": {
            "local_asset_ref_count": len(local_asset_refs),
            "missing_local_assets": missing_local_assets,
            "passed": not missing_local_assets,
        },
        "visual_baseline": {
            "aesthetic_score_100": aesthetic_score,
            "quality_gate_passed": bool(
                page_quality_report.get("passed")
            ),
            "page_pattern_count": len(pattern_ids),
            "page_patterns": pattern_ids,
            "auto_split_slide_count": sum(
                1 for slide_id in deck_ids if str(slide_id).endswith("-detail")
            ),
        },
        "asset_rights_checks": rights_checks,
    }
    return report
