from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.templates.page_patterns import (
    page_pattern_layouts,
    page_pattern_recipes,
)

ROOT = Path(__file__).resolve().parents[2]

ALIASES = {
    "baseline": "baseline_default",
    "baseline_default": "baseline_default",
    "default": "baseline_default",
    "默认": "baseline_default",
    "默认模板": "baseline_default",
    "swiss": "swiss-theme",
    "swiss-theme": "swiss-theme",
    "swiss theme": "swiss-theme",
    "瑞士": "swiss-theme",
    "瑞士风格": "swiss-theme",
    "瑞士风格的ppt": "swiss-theme",
    "瑞士国际主义": "swiss-theme",
}


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Template JSON must be an object: {path}")
    return value


def resolve_template_id(template_id: str | None = None, style_request: str | None = None) -> str:
    if template_id:
        key = template_id.strip().lower()
        return ALIASES.get(key, template_id.strip())
    request = (style_request or "").strip().lower().replace(" ", "")
    for alias, resolved in ALIASES.items():
        if alias.replace(" ", "") in request:
            return resolved
    return "baseline_default"


def _baseline_package() -> dict[str, Any]:
    parameters = _read_json(ROOT / "templates/baseline/template_parameters.json")
    tokens = _read_json(ROOT / "templates/baseline/design_tokens.json")
    layouts = parameters.get("registered_layouts", [])
    return {
        "schema_version": "1.0.0",
        "template_id": "baseline_default",
        "template_name": "Baseline Default",
        "layout_family": "E01-E16",
        "preview_html": "templates/baseline/baseline_ppt_design_system.html",
        "design_tokens": tokens,
        "registered_layouts": layouts,
        "topology_recipes": [
            {
                "recipe_id": item["layout_id"],
                "page_roles": item.get("page_roles", []),
                "semantic_primitives": item.get("page_roles", []),
                "component_mix": item.get("components", []),
                "composition_rationale": item.get("name", ""),
                "capacity": {},
                "fallback": [],
            }
            for item in layouts
        ],
        "component_variants": {},
        "image_slots": parameters.get("image_slots", []),
        "validation_rules": parameters.get("layout_lock", {}),
    }


def load_template_package(
    template_id: str | None = None,
    *,
    style_request: str | None = None,
    adherence_mode: str = "adaptive",
) -> dict[str, Any]:
    resolved = resolve_template_id(template_id, style_request)
    if adherence_mode not in {"strict", "adaptive", "inspired"}:
        raise ValueError(f"Unsupported adherence mode: {adherence_mode}")
    if resolved == "baseline_default":
        package = _baseline_package()
    else:
        package_dir = ROOT / "templates/distilled" / resolved
        if not package_dir.exists():
            raise ValueError(f"Unknown template_id: {resolved}")
        manifest = _read_json(package_dir / "template_manifest.json")
        package = {
            **manifest,
            "design_tokens": _read_json(package_dir / "design_tokens.json"),
            "registered_layouts": _read_json(package_dir / "registered_layouts.json").get("layouts", []),
            "topology_recipes": _read_json(package_dir / "topology_recipes.json").get("recipes", []),
            "component_variants": _read_json(package_dir / "component_variants.json"),
            "image_slots": _read_json(package_dir / "image_slots.json").get("slots", []),
            "validation_rules": _read_json(package_dir / "validation_rules.json"),
        }
    existing_layout_ids = {
        item["layout_id"] for item in package["registered_layouts"]
    }
    existing_recipe_ids = {
        item["recipe_id"] for item in package["topology_recipes"]
    }
    package["registered_layouts"] = [
        *package["registered_layouts"],
        *[
            item
            for item in page_pattern_layouts()
            if item["layout_id"] not in existing_layout_ids
        ],
    ]
    package["topology_recipes"] = [
        *package["topology_recipes"],
        *[
            item
            for item in page_pattern_recipes()
            if item["recipe_id"] not in existing_recipe_ids
        ],
    ]
    package["adherence_mode"] = adherence_mode
    registered_ids = {item["layout_id"] for item in package["registered_layouts"]}
    recipe_ids = {item["recipe_id"] for item in package["topology_recipes"]}
    if adherence_mode == "strict" and not recipe_ids.issubset(registered_ids):
        raise ValueError(f"Template recipes are not registered: {sorted(recipe_ids - registered_ids)}")
    return package


def select_recipe(
    template_package: dict[str, Any],
    semantic_primitives: list[str],
    page_role: str = "content",
) -> dict[str, Any]:
    recipes = template_package.get("topology_recipes", [])
    requested = set(semantic_primitives)
    ranked: list[tuple[int, dict[str, Any]]] = []
    for recipe in recipes:
        supported = set(recipe.get("semantic_primitives", []))
        roles = set(recipe.get("page_roles", []))
        score = len(requested & supported) * 10
        if page_role in roles:
            score += 4
        ranked.append((score, recipe))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if ranked and ranked[0][0] > 0:
        return ranked[0][1]
    if template_package.get("adherence_mode") == "strict":
        raise ValueError(
            f"No {template_package['template_id']} recipe supports semantics: {semantic_primitives}"
        )
    if ranked:
        return ranked[0][1]
    raise ValueError(f"Template has no topology recipes: {template_package['template_id']}")
