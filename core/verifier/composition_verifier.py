from __future__ import annotations

from typing import Any


def validate_composition_complexity(slide_intent_ir: dict[str, Any], slide_composition_ir: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    role = slide_intent_ir.get("slide_role")
    primitives = slide_intent_ir.get("semantic_primitives", [])
    components = [
        zone
        for zone in slide_composition_ir.get("zones", [])
        if zone.get("component_type") not in ["enterprise-header", "enterprise-footer"]
    ]
    simple_roles = {"cover", "section", "closing", "simple_metric_page"}

    if role not in simple_roles and len(components) < 2:
        issues.append({"severity": "error", "code": "TOO_FEW_COMPONENTS"})
    if len(primitives) >= 3 and len(components) < 3:
        issues.append({"severity": "error", "code": "SEMANTICS_NOT_EXPRESSED"})

    component_types = {zone.get("component_type") for zone in components}
    if "source_reference" in primitives and not ({"source-band", "source-note"} & component_types):
        issues.append({"severity": "error", "code": "MISSING_SOURCE_BAND"})
    if any(p in primitives for p in ["connector_flow", "method_to_implementation", "cause_to_action"]):
        if not slide_composition_ir.get("connectors") and "dv-arrow" not in component_types:
            issues.append({"severity": "error", "code": "MISSING_CONNECTOR"})
    return issues
