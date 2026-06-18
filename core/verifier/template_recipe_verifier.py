from __future__ import annotations

from typing import Any


def validate_template_recipe_bindings(
    slide_intent_ir: dict[str, Any],
    slide_composition_ir: dict[str, Any],
    template_package: dict[str, Any],
) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    registered = {item["layout_id"] for item in template_package.get("registered_layouts", [])}
    recipes = {item["recipe_id"]: item for item in template_package.get("topology_recipes", [])}
    compositions = {item["slide_id"]: item for item in slide_composition_ir.get("slides", [])}
    strict = template_package.get("adherence_mode") == "strict"
    for intent in slide_intent_ir.get("slides", []):
        layout_id = intent.get("template_layout_id")
        recipe_id = intent.get("recipe_id")
        if layout_id not in registered:
            issues.append({"severity": "error", "code": "UNREGISTERED_LAYOUT", "slide_id": intent["slide_id"], "layout_id": layout_id})
        if recipe_id not in recipes:
            issues.append({"severity": "error", "code": "UNKNOWN_RECIPE", "slide_id": intent["slide_id"], "recipe_id": recipe_id})
            continue
        composition = compositions.get(intent["slide_id"], {})
        if composition.get("recipe_id") != recipe_id:
            issues.append({"severity": "error", "code": "RECIPE_BINDING_MISMATCH", "slide_id": intent["slide_id"]})
        if strict:
            allowed = set(recipes[recipe_id].get("component_mix", []))
            actual = {
                zone.get("component_type")
                for zone in composition.get("zones", [])
                if zone.get("component_type")
            }
            if not actual.issubset(allowed):
                issues.append({
                    "severity": "error",
                    "code": "STRICT_RECIPE_COMPONENT_VIOLATION",
                    "slide_id": intent["slide_id"],
                    "unexpected": sorted(actual - allowed),
                })
    return issues
