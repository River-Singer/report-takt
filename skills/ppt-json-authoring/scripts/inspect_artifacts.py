from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("manifest root must be an object")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize an artifact_manifest.json file.")
    parser.add_argument("manifest_path", type=Path)
    args = parser.parse_args()

    manifest = load_json(args.manifest_path)
    artifacts = manifest.get("artifacts", [])
    if not isinstance(artifacts, list):
        raise ValueError("artifacts must be an array")

    by_type: Counter[str] = Counter()
    by_status: Counter[str] = Counter()
    delivery = []
    for item in artifacts:
        if not isinstance(item, dict):
            continue
        by_type[str(item.get("artifact_type", "unknown"))] += 1
        by_status[str(item.get("status", "unknown"))] += 1
        if item.get("delivery"):
            delivery.append(item.get("logical_path") or item.get("artifact_id"))

    summary = {
        "schema_version": "1.0.0",
        "run_id": manifest.get("run_id"),
        "workspace_id": manifest.get("workspace_id"),
        "artifact_count": len(artifacts),
        "by_type": dict(sorted(by_type.items())),
        "by_status": dict(sorted(by_status.items())),
        "delivery_artifacts": delivery,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
