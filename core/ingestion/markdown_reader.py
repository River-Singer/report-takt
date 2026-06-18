from __future__ import annotations

from pathlib import Path


def read_text_input(path: Path) -> dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(path)
    text = path.read_text(encoding="utf-8")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    title = lines[0].lstrip("# ").strip() if lines else path.stem
    return {
        "source_id": path.stem,
        "source_name": path.name,
        "source_type": path.suffix.lower().lstrip(".") or "text",
        "title": title,
        "text": text,
        "line_count": len(text.splitlines()),
        "char_count": len(text),
    }
