from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from core.ir.validators import validate_ir
from core.templates.page_patterns import PAGE_PATTERN_SPECS


ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / "templates" / "industry_recipe_sets.json"


@lru_cache(maxsize=1)
def load_industry_recipe_sets() -> dict[str, Any]:
    with REGISTRY_PATH.open("r", encoding="utf-8-sig") as handle:
        registry = json.load(handle)
    report = validate_ir("industry_recipe_sets", registry)
    if not report["passed"]:
        raise ValueError(
            f"Industry recipe registry validation failed: {report['issues']}"
        )
    known_patterns = set(PAGE_PATTERN_SPECS)
    unknown = sorted(
        {
            pattern
            for industry in registry["industries"]
            for pattern in industry["preferred_patterns"]
            if pattern not in known_patterns
        }
    )
    if unknown:
        raise ValueError(
            f"Industry recipe registry contains unknown patterns: {unknown}"
        )
    return registry
