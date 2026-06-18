from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from core.ir.validators import validate_ir


ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "templates/page_patterns.json"
GENERIC_SEMANTICS = {
    "action",
    "comparison",
    "conclusion",
    "decision",
    "ledger",
    "metric",
    "process",
    "summary",
    "system_relationship",
    "time",
}


@lru_cache(maxsize=1)
def load_page_pattern_registry() -> dict[str, Any]:
    with REGISTRY_PATH.open("r", encoding="utf-8-sig") as handle:
        registry = json.load(handle)
    if not isinstance(registry, dict):
        raise ValueError("Page pattern registry must be a JSON object.")
    report = validate_ir("page_pattern_registry", registry)
    if not report["passed"]:
        raise ValueError(
            f"Page pattern registry validation failed: {report['issues']}"
        )
    pattern_ids = [
        item["pattern_id"] for item in registry.get("patterns", [])
    ]
    layout_ids = [
        item["layout_id"] for item in registry.get("patterns", [])
    ]
    if len(pattern_ids) != len(set(pattern_ids)):
        raise ValueError("Duplicate pattern_id in page pattern registry.")
    if len(layout_ids) != len(set(layout_ids)):
        raise ValueError("Duplicate layout_id in page pattern registry.")
    return registry


def page_pattern_specs() -> dict[str, dict[str, Any]]:
    return {
        item["pattern_id"]: dict(item)
        for item in load_page_pattern_registry()["patterns"]
    }


def page_pattern_layouts() -> list[dict[str, Any]]:
    return [
        {
            "layout_id": item["layout_id"],
            "name": item["name"],
            "page_roles": item["page_roles"],
            "components": item["components"],
        }
        for item in load_page_pattern_registry()["patterns"]
    ]


def page_pattern_recipes() -> list[dict[str, Any]]:
    return [
        {
            "recipe_id": item["layout_id"],
            "pattern_id": item["pattern_id"],
            "page_roles": item["page_roles"],
            "semantic_primitives": [
                item["pattern_id"],
                *item["trigger_semantics"],
            ],
            "trigger_semantics": item["trigger_semantics"],
            "required_layers": item["required_layers"],
            "component_mix": item["components"],
            "density": item["density"],
            "visual_dominance_ratio": item[
                "visual_dominance_ratio"
            ],
            "composition_rationale": item["composition_rationale"],
            "capacity": item["capacity"],
            "fallback": item["fallback"],
        }
        for item in load_page_pattern_registry()["patterns"]
    ]


def select_page_pattern(
    semantic_primitives: list[str] | set[str],
    page_role: str,
    *,
    title_context: str = "",
) -> tuple[str | None, dict[str, Any]]:
    requested = set(semantic_primitives)
    ranked: list[tuple[int, int, str, dict[str, Any]]] = []
    for item in load_page_pattern_registry()["patterns"]:
        triggers = set(item["trigger_semantics"])
        matched = sorted(requested & triggers)
        matched_domain = [
            value for value in matched if value not in GENERIC_SEMANTICS
        ]
        matched_generic = [
            value for value in matched if value in GENERIC_SEMANTICS
        ]
        semantic_score = (
            len(matched_domain) * 20 + len(matched_generic) * 3
        )
        role_score = 6 if page_role in item["page_roles"] else 0
        legacy_matches = [
            hint
            for hint in item.get("legacy_title_hints", [])
            if hint and hint in title_context
        ]
        legacy_score = len(legacy_matches)
        total = semantic_score + role_score + legacy_score
        ranked.append(
            (
                total,
                int(item.get("priority", 0)),
                item["pattern_id"],
                {
                    "pattern_id": item["pattern_id"],
                    "score": total,
                    "semantic_score": semantic_score,
                    "role_score": role_score,
                    "legacy_title_score": legacy_score,
                    "matched_semantics": matched,
                    "matched_domain_semantics": matched_domain,
                    "matched_generic_semantics": matched_generic,
                    "matched_legacy_hints": legacy_matches,
                    "selection_source": (
                        "semantic_primitives"
                        if semantic_score
                        else "legacy_title_fallback"
                        if legacy_score
                        else "none"
                    ),
                },
            )
        )
    ranked.sort(
        key=lambda value: (value[0], value[1], value[2]),
        reverse=True,
    )
    if not ranked or ranked[0][0] <= 0:
        return None, {
            "pattern_id": None,
            "score": 0,
            "semantic_score": 0,
            "role_score": 0,
            "legacy_title_score": 0,
            "matched_semantics": [],
            "matched_domain_semantics": [],
            "matched_generic_semantics": [],
            "matched_legacy_hints": [],
            "selection_source": "none",
        }
    winner = ranked[0]
    if (
        not winner[3]["matched_domain_semantics"]
        and winner[3]["legacy_title_score"] == 0
    ):
        return None, {
            **winner[3],
            "pattern_id": None,
            "selection_source": "generic_semantics_only",
        }
    if winner[3]["semantic_score"] == 0:
        competing_role_only = [
            item for item in ranked if item[3]["role_score"] > 0
        ]
        if len(competing_role_only) > 1 and winner[3][
            "legacy_title_score"
        ] == 0:
            return None, {
                **winner[3],
                "pattern_id": None,
                "selection_source": "ambiguous_role_only",
            }
    return winner[2], winner[3]


PAGE_PATTERN_SPECS = page_pattern_specs()
