from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Any


def verify_pptx_structure(pptx_path: Path) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    metrics: dict[str, Any] = {
        "slide_count": 0,
        "shape_count": 0,
        "picture_count": 0,
        "media_file_count": 0,
        "has_text": False,
    }

    if not pptx_path.exists():
        return {
            "schema_version": "1.0.0",
            "passed": False,
            "issues": [{"severity": "error", "code": "PPTX_NOT_FOUND", "path": str(pptx_path)}],
            "metrics": metrics,
        }

    with zipfile.ZipFile(pptx_path) as archive:
        names = archive.namelist()
        slide_names = sorted(n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n))
        media_files = [n for n in names if n.startswith("ppt/media/") and not n.endswith("/")]
        metrics["slide_count"] = len(slide_names)
        metrics["media_file_count"] = len(media_files)

        for slide_name in slide_names:
            xml = archive.read(slide_name).decode("utf-8", errors="ignore")
            metrics["shape_count"] += xml.count("<p:sp>")
            metrics["picture_count"] += xml.count("<p:pic>")
            if "<a:t>" in xml:
                metrics["has_text"] = True

    if metrics["slide_count"] == 0:
        issues.append({"severity": "error", "code": "NO_SLIDES"})
    if metrics["shape_count"] < 8:
        issues.append({"severity": "error", "code": "TOO_FEW_NATIVE_SHAPES", "shape_count": metrics["shape_count"]})
    if not metrics["has_text"]:
        issues.append({"severity": "error", "code": "NO_NATIVE_TEXT"})
    if metrics["picture_count"] > 0 and metrics["shape_count"] < metrics["picture_count"] * 3:
        issues.append({"severity": "error", "code": "FULL_SLIDE_IMAGE_SUSPECT"})

    return {
        "schema_version": "1.0.0",
        "passed": not any(issue["severity"] == "error" for issue in issues),
        "issues": issues,
        "metrics": metrics,
    }
