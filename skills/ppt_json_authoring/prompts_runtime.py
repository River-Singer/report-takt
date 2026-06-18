from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def swiss_distilled_recipe_ids() -> list[str]:
    source = ROOT / "skills/ppt-json-authoring/scripts/build_distilled_theme_docs.py"
    spec = importlib.util.spec_from_file_location("distilled_theme_builder", source)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load distilled theme builder: {source}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return [item[0] for item in module.LAYOUT_RECIPES["swiss-theme"]]
