from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from skills.ppt_json_authoring_runtime import SWISS_RUNTIME_PACKAGE


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    target = ROOT / "templates/distilled/swiss-theme"
    target.mkdir(parents=True, exist_ok=True)
    write_json(target / "template_manifest.json", SWISS_RUNTIME_PACKAGE["manifest"])
    write_json(target / "design_tokens.json", SWISS_RUNTIME_PACKAGE["design_tokens"])
    write_json(target / "registered_layouts.json", {"schema_version": "1.0.0", "layouts": SWISS_RUNTIME_PACKAGE["registered_layouts"]})
    write_json(target / "topology_recipes.json", {"schema_version": "1.0.0", "recipes": SWISS_RUNTIME_PACKAGE["topology_recipes"]})
    write_json(target / "component_variants.json", SWISS_RUNTIME_PACKAGE["component_variants"])
    write_json(target / "image_slots.json", {"schema_version": "1.0.0", "slots": SWISS_RUNTIME_PACKAGE["image_slots"]})
    write_json(target / "validation_rules.json", SWISS_RUNTIME_PACKAGE["validation_rules"])
    shutil.copy2(ROOT / "doc/swiss_theme.html", target / "preview.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
