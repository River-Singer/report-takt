from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def _configured_secret(name: str) -> bool:
    value = os.getenv(name, "").strip()
    return bool(value and value not in {"<your-key>", "<AIHUBMIX_API_KEY>"})


def detect_agent_platform(explicit: str | None = None) -> dict[str, Any]:
    if explicit:
        platform = explicit
    elif (
        os.getenv("CODEX_THREAD_ID")
        or os.getenv("CODEX_SHELL")
        or "Codex" in os.getenv("CODEX_INTERNAL_ORIGINATOR_OVERRIDE", "")
    ):
        platform = "codex"
    else:
        platform = "generic"
    aihubmix_available = _configured_secret("AIHUBMIX_API_KEY")
    return {
        "platform": platform,
        "codex_available": platform == "codex",
        "imagegen_available": platform == "codex",
        "aihubmix_image_available": aihubmix_available,
        "image_generation_available": (
            platform == "codex" or aihubmix_available
        ),
    }


def resolve_image_generation(
    agent_info: dict[str, Any],
    requested_mode: str,
) -> dict[str, Any]:
    provider = (
        "codex_imagegen"
        if agent_info["codex_available"]
        else "aihubmix"
    )
    available = (
        agent_info["imagegen_available"]
        if provider == "codex_imagegen"
        else agent_info["aihubmix_image_available"]
    )
    if requested_mode == "auto":
        mode = (
            "offer"
            if provider == "codex_imagegen" or not available
            else "on"
        )
    else:
        mode = requested_mode
    setup_required = (
        provider == "aihubmix"
        and mode == "offer"
        and not available
    )
    setup_request = (
        {
            "required": True,
            "question": "当前未配置 AiHubMix API Key，是否需要为本次汇报生成配图？",
            "options": [
                {
                    "value": "skip",
                    "label": "不需要配图",
                    "action": "set image mode to off and continue",
                },
                {
                    "value": "configure",
                    "label": "需要配图",
                    "action": (
                        "collect AIHUBMIX_API_KEY through a secure secret "
                        "input dialog, save it to .env, then rerun with "
                        "image mode on"
                    ),
                },
            ],
            "credential_env": "AIHUBMIX_API_KEY",
            "credential_storage": ".env",
            "must_not_echo_secret": True,
        }
        if setup_required
        else None
    )
    return {
        "provider": provider,
        "available": available,
        "mode": mode,
        "setup_required": setup_required,
        "setup_request": setup_request,
    }


def _swiss_prompt(concept: str, ratio: str, asset_type: str) -> str:
    if asset_type == "system_relationship":
        subject = f"解释“{concept}”的系统关系"
        medium = "横向 Swiss Style 信息图"
    else:
        subject = f"表现“{concept}”的真实企业办公与协作场景"
        medium = "Swiss editorial documentary 纪实摄影"
    return (
        f"生成一张{medium}，{subject}。"
        "使用严格 12/16 列网格、直角模块、1px 发丝线、黑白灰和单一 IKB 蓝强调色，冷静克制，大量留白。"
        f"目标构图比例 {ratio}，主体位于中央安全区。"
        "只生成内容区素材，不要页眉、页脚、页码、标题栏、公司 Logo、保密级别、署名、装饰边框或完整 PPT 页面。"
        "不要渐变、阴影、圆角、3D、卡通、霓虹、SaaS 模板感或虚构品牌。"
    )


def _asset_strategy_for_layout(
    asset: dict[str, Any],
    recipe_id: str | None,
) -> dict[str, Any]:
    strategy = dict(
        asset.get("asset_render_strategy")
        or {
            "strategy": "use_as_is",
            "readability_risk": "low",
            "annotation_required": False,
            "redraw_required_if_unreadable": True,
        }
    )
    display_boxes = {
        "B2B03": (820, 356),
        "B2B05": (744, 402),
        "B2B06": (744, 402),
        "B2B07": (624, 188),
        "B2B08": (736, 330),
    }
    box = display_boxes.get(str(recipe_id))
    width = int(asset.get("pixel_width", 0) or 0)
    height = int(asset.get("pixel_height", 0) or 0)
    if not box or not width or not height:
        return strategy
    source_ratio = width / height
    display_ratio = box[0] / box[1]
    ratio_mismatch = abs(source_ratio - display_ratio) / max(
        source_ratio, display_ratio
    )
    projected_scale = box[0] / width
    if ratio_mismatch >= 0.24:
        strategy.update(
            {
                "strategy": "crop_annotate",
                "readability_risk": (
                    "high" if projected_scale < 0.45 else "medium"
                ),
                "annotation_required": True,
                "redraw_required_if_unreadable": True,
                "layout_ratio_mismatch": round(ratio_mismatch, 3),
                "projected_scale": round(projected_scale, 3),
                "minimum_readable_width_px": box[0],
            }
        )
    return strategy


def build_visual_asset_briefs(
    *,
    slide_briefs: list[dict[str, Any]],
    template_package: dict[str, Any],
    run_context: dict[str, Any],
    source_assets: dict[str, Any],
    store_run_dir: Path,
    visual_asset_plan: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    selection = run_context.get("image_generation", {})
    if not selection:
        selection = run_context.get("codex_image_generation", {})
    mode = selection.get("mode", "off")
    platform = run_context.get("agent_platform", {}).get(
        "platform", "generic"
    )
    provider = "codex_imagegen" if platform == "codex" else "aihubmix"
    provider_available = bool(selection.get("available"))
    enabled = mode == "on"

    recipes = {
        item["recipe_id"]: item
        for item in template_package.get("topology_recipes", [])
    }
    image_slots = template_package.get("image_slots", [])
    if isinstance(image_slots, dict):
        image_slots = image_slots.get("slots", [])
    slots_by_layout: dict[str, list[dict[str, Any]]] = {}
    for slot in image_slots:
        for layout_id in slot.get("allowed_layouts", []):
            slots_by_layout.setdefault(layout_id, []).append(slot)

    existing_images = source_assets.get("images", [])
    assessed_assets = (
        (visual_asset_plan or {}).get("source_asset_assessment", [])
    )
    briefs: list[dict[str, Any]] = []
    actions: list[dict[str, Any]] = []
    for brief in slide_briefs:
        recipe_id = brief.get("recipe_id") or brief.get(
            "template_layout_id"
        )
        recipe = recipes.get(recipe_id, {})
        semantics = set(brief.get("semantic_primitives", [])) | set(
            recipe.get("semantic_primitives", [])
        )
        candidates = slots_by_layout.get(recipe_id, [])
        assets: list[dict[str, Any]] = [
            {
                "asset_id": item["asset_id"],
                "image_slot_id": (
                    candidates[0]["slot_id"] if candidates else None
                ),
                "asset_strategy": "reuse_source",
                "source_type": "user_uploaded",
                "aspect_ratio": (
                    candidates[0]["aspect_ratio"] if candidates else "auto"
                ),
                "fit": item.get("fit", "contain"),
                "resolved_path": item.get("resolved_path"),
                "status": "completed",
                "must_preserve": item.get("must_preserve", True),
                "recommended_role": item.get(
                    "recommended_role", "main_evidence_image"
                ),
                "required_annotations": item.get(
                    "required_annotations", []
                ),
                "asset_render_strategy": _asset_strategy_for_layout(
                    item,
                    recipe_id,
                ),
                "pixel_width": item.get("pixel_width"),
                "pixel_height": item.get("pixel_height"),
                "rights_status": "user_provided",
                "rights_basis": "uploaded_by_user_for_this_run",
                "forbidden_degradation": item.get(
                    "forbidden_degradation", []
                ),
                "deliver_to_user": False,
                "content_area_only": True,
            }
            for item in assessed_assets
            if brief["slide_id"] in item.get("recommended_slide_ids", [])
            and item.get("resolved_path")
        ]
        if not assets and candidates and (
            {"image", "system_relationship"} & semantics
            or recipe_id in {"SW17", "SW22"}
        ):
            slot = candidates[0]
            asset_type = (
                "system_relationship"
                if "system_relationship" in semantics or recipe_id == "SW17"
                else "documentary"
            )
            if mode == "offer":
                strategy = "awaiting_user_choice"
            elif enabled and provider == "codex_imagegen":
                strategy = "generate_with_codex"
            elif enabled:
                strategy = "generate_with_api"
            else:
                strategy = "omit"
            asset_id = f"asset:{brief['slide_id']}:{asset_type}"
            expected_path = (
                store_run_dir
                / "generated_assets"
                / f"{brief['slide_id']}-{asset_type}.png"
            )
            prompt = _swiss_prompt(
                brief.get("message") or brief.get("title", ""),
                slot["aspect_ratio"],
                asset_type,
            )
            asset = {
                "asset_id": asset_id,
                "image_slot_id": slot["slot_id"],
                "asset_strategy": strategy,
                "provider": provider if strategy.startswith("generate") else None,
                "aspect_ratio": slot["aspect_ratio"],
                "fit": slot.get("fit", "cover"),
                "prompt": prompt,
                "expected_path": str(expected_path),
                "deliver_to_user": False,
                "content_area_only": True,
                "asset_render_strategy": {
                    "strategy": "use_as_is",
                    "readability_risk": "low",
                    "annotation_required": False,
                    "redraw_required_if_unreadable": True,
                },
                "rights_status": "generated_for_run",
                "rights_basis": "generated_asset_provider_terms",
                "status": (
                    "pending_generation"
                    if strategy.startswith("generate")
                    else "awaiting_user_choice"
                    if strategy == "awaiting_user_choice"
                    else strategy
                ),
            }
            assets.append(asset)
            if strategy.startswith("generate"):
                actions.append(
                    {
                        "action_id": f"imagegen:{brief['slide_id']}",
                        "operation": "generate",
                        "provider": provider,
                        "provider_available": provider_available,
                        "tool": (
                            "image_gen"
                            if provider == "codex_imagegen"
                            else "aihubmix_images"
                        ),
                        "status": (
                            "pending_agent_execution"
                            if provider == "codex_imagegen"
                            else "pending_pipeline_execution"
                        ),
                        "slide_id": brief["slide_id"],
                        "asset_id": asset_id,
                        "prompt": prompt,
                        "expected_path": str(expected_path),
                        "image_slot_id": slot["slot_id"],
                        "aspect_ratio": slot["aspect_ratio"],
                        "size": os.getenv(
                            "AIHUBMIX_IMAGE_SIZE", "1536x1024"
                        ),
                        "quality": os.getenv(
                            "AIHUBMIX_IMAGE_QUALITY", "auto"
                        ),
                        "model": os.getenv(
                            "AIHUBMIX_IMAGE_MODEL", "gpt-image-2"
                        ),
                    }
                )
        briefs.append(
            {
                "schema_version": "1.0.0",
                "slide_id": brief["slide_id"],
                "assets": assets,
            }
        )

    action_manifest = {
        "schema_version": "1.0.0",
        "agent_platform": platform,
        "provider": provider,
        "mode": mode,
        "requires_user_confirmation": mode == "offer",
        "user_decision": run_context.get("user_interaction", {}).get(
            "image_setup_request"
        ),
        "execution_policy": (
            "agent_executes_imagegen_then_reruns_render"
            if provider == "codex_imagegen"
            else "pipeline_executes_aihubmix_before_render"
        ),
        "actions": actions,
    }
    return briefs, action_manifest
