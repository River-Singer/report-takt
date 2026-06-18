from __future__ import annotations

from pathlib import Path
from typing import Any
import zipfile
import xml.etree.ElementTree as ET


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}


def _text_from_run_container(node: ET.Element) -> str:
    parts: list[str] = []
    for child in node.iter():
        if child.tag == f"{{{W_NS}}}t":
            parts.append(child.text or "")
        elif child.tag == f"{{{W_NS}}}tab":
            parts.append("\t")
        elif child.tag == f"{{{W_NS}}}br":
            parts.append("\n")
    return "".join(parts).strip()


def _paragraph_text(paragraph: ET.Element) -> str:
    return _text_from_run_container(paragraph)


def _table_text(table: ET.Element) -> list[str]:
    rows: list[str] = []
    for row in table.findall("w:tr", NS):
        cells = []
        for cell in row.findall("w:tc", NS):
            paragraphs = [
                _paragraph_text(paragraph)
                for paragraph in cell.findall(".//w:p", NS)
            ]
            cell_text = " ".join(p for p in paragraphs if p).strip()
            cells.append(cell_text)
        if any(cells):
            rows.append(" | ".join(cells))
    return rows


def _iter_body_blocks(root: ET.Element) -> tuple[list[str], int]:
    body = root.find("w:body", NS)
    if body is None:
        return [], 0

    blocks: list[str] = []
    table_count = 0
    for child in body:
        if child.tag == f"{{{W_NS}}}p":
            text = _paragraph_text(child)
            if text:
                blocks.append(text)
        elif child.tag == f"{{{W_NS}}}tbl":
            table_count += 1
            rows = _table_text(child)
            if rows:
                blocks.append("\n".join(rows))
    return blocks, table_count


def read_docx_input(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)

    with zipfile.ZipFile(path) as archive:
        document_xml = archive.read("word/document.xml")

    root = ET.fromstring(document_xml)
    blocks, table_count = _iter_body_blocks(root)
    text = "\n\n".join(blocks)
    title = blocks[0] if blocks else path.stem

    return {
        "source_id": path.stem,
        "source_name": path.name,
        "source_type": "docx",
        "title": title,
        "text": text,
        "paragraph_count": sum(1 for block in blocks if "\n" not in block),
        "table_count": table_count,
        "block_count": len(blocks),
        "char_count": len(text),
    }
