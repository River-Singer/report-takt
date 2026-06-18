from __future__ import annotations

from pathlib import Path
from typing import Any

from core.ingestion.docx_reader import read_docx_input
from core.ingestion.markdown_reader import read_text_input


TEXT_EXTENSIONS = {".md", ".markdown", ".txt"}


def read_input(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return read_docx_input(path)
    if suffix in TEXT_EXTENSIONS:
        return read_text_input(path)
    raise ValueError(f"Unsupported input type: {path.suffix}")
