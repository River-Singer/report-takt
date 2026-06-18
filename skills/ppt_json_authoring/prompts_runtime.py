from __future__ import annotations

import importlib.util
import re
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


def audit_prompt_coverage() -> dict[str, object]:
    skill_dir = ROOT / "skills" / "ppt-json-authoring"
    prompts_dir = skill_dir / "prompts"
    registry_text = (skill_dir / "atomic_registry.yaml").read_text(
        encoding="utf-8"
    )
    sop_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    prompt_files = sorted(
        path.name for path in prompts_dir.glob("*.prompt.md")
    )
    registered_paths = re.findall(
        r"^\s+prompt:\s+prompts/([^\s]+\.prompt\.md)\s*$",
        registry_text,
        flags=re.MULTILINE,
    )
    atomic_skills = re.findall(
        r"^\s{2}([a-zA-Z0-9_]+):\s*$",
        registry_text,
        flags=re.MULTILINE,
    )
    prompt_set = set(prompt_files)
    registered_set = set(registered_paths)
    issues = [
        *[
            {
                "severity": "error",
                "code": "PROMPT_NOT_REGISTERED",
                "prompt": item,
            }
            for item in sorted(prompt_set - registered_set)
        ],
        *[
            {
                "severity": "error",
                "code": "REGISTERED_PROMPT_MISSING",
                "prompt": item,
            }
            for item in sorted(registered_set - prompt_set)
        ],
        *[
            {
                "severity": "error",
                "code": "ATOMIC_SKILL_NOT_IN_SOP",
                "atomic_skill": item,
            }
            for item in atomic_skills
            if f"`{item}`" not in sop_text
        ],
    ]
    return {
        "schema_version": "1.0.0",
        "passed": not issues,
        "prompt_file_count": len(prompt_files),
        "registered_prompt_count": len(registered_paths),
        "atomic_skill_count": len(atomic_skills),
        "issues": issues,
    }
