from __future__ import annotations

from pathlib import Path
from typing import Any
import zipfile
import xml.etree.ElementTree as ET
import posixpath
import struct


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
NS = {"w": W_NS, "a": A_NS, "r": R_NS, "wp": WP_NS}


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
        "source_path": str(path.resolve()),
        "title": title,
        "text": text,
        "paragraph_count": sum(1 for block in blocks if "\n" not in block),
        "table_count": table_count,
        "block_count": len(blocks),
        "char_count": len(text),
    }


def _relationship_targets(archive: zipfile.ZipFile) -> dict[str, str]:
    rels_name = "word/_rels/document.xml.rels"
    if rels_name not in archive.namelist():
        return {}
    root = ET.fromstring(archive.read(rels_name))
    targets: dict[str, str] = {}
    for relationship in root.findall(f"{{{PR_NS}}}Relationship"):
        relationship_id = relationship.attrib.get("Id")
        target = relationship.attrib.get("Target")
        if relationship_id and target:
            targets[relationship_id] = posixpath.normpath(
                posixpath.join("word", target)
            )
    return targets


def extract_docx_media(
    path: Path,
    output_dir: Path,
    *,
    source_index: int = 1,
) -> list[dict[str, Any]]:
    """Extract embedded DOCX images with nearby document context."""

    output_dir.mkdir(parents=True, exist_ok=True)
    assets: list[dict[str, Any]] = []
    with zipfile.ZipFile(path) as archive:
        relationships = _relationship_targets(archive)
        root = ET.fromstring(archive.read("word/document.xml"))
        body = root.find("w:body", NS)
        if body is None:
            return []
        blocks = list(body)
        block_texts = [_text_from_run_container(block) for block in blocks]
        asset_order = 0
        for block_index, block in enumerate(blocks):
            relationship_ids = [
                blip.attrib.get(f"{{{R_NS}}}embed")
                for blip in block.findall(".//a:blip", NS)
            ]
            relationship_ids = [item for item in relationship_ids if item]
            if not relationship_ids:
                continue
            extent = block.find(".//wp:extent", NS)
            width_emu = int(extent.attrib.get("cx", 0)) if extent is not None else 0
            height_emu = int(extent.attrib.get("cy", 0)) if extent is not None else 0
            context_before = [
                text
                for text in block_texts[max(0, block_index - 3) : block_index]
                if text
            ]
            context_after = [
                text
                for text in block_texts[block_index + 1 : block_index + 4]
                if text
            ]
            context = " ".join([*context_before, *context_after])
            for relationship_id in relationship_ids:
                member = relationships.get(relationship_id)
                if not member or member not in archive.namelist():
                    continue
                asset_order += 1
                suffix = Path(member).suffix.lower() or ".bin"
                filename = (
                    f"source-{source_index:02d}-asset-{asset_order:02d}{suffix}"
                )
                target = output_dir / filename
                image_bytes = archive.read(member)
                target.write_bytes(image_bytes)
                pixel_width = 0
                pixel_height = 0
                if (
                    suffix == ".png"
                    and len(image_bytes) >= 24
                    and image_bytes[:8] == b"\x89PNG\r\n\x1a\n"
                ):
                    pixel_width, pixel_height = struct.unpack(
                        ">II", image_bytes[16:24]
                    )
                lowered = context.lower()
                asset_id = f"src-{source_index:02d}-asset-{asset_order:02d}"
                assets.append(
                    {
                        "asset_id": asset_id,
                        "asset_type": "image",
                        "source_type": "user_uploaded",
                        "source_document": path.name,
                        "source_document_path": str(path.resolve()),
                        "source_order": asset_order,
                        "relationship_id": relationship_id,
                        "archive_member": member,
                        "context_before": context_before,
                        "context_after": context_after,
                        "context": context,
                        "width_emu": width_emu,
                        "height_emu": height_emu,
                        "pixel_width": pixel_width,
                        "pixel_height": pixel_height,
                        "resolved_path": str(target.resolve()),
                        "status": "completed",
                        "fit": "contain",
                        "must_preserve": True,
                        "contains_numbers": any(char.isdigit() for char in context),
                        "contains_relationships": any(
                            term in context
                            for term in ("关系", "协同", "并行", "连接", "流程")
                        ),
                        "contains_comparison": any(
                            term in context for term in ("对比", "竞品", "比较")
                        ),
                        "contains_timeline": any(
                            term in context for term in ("时间", "阶段", "推进")
                        ),
                        "contains_decision_evidence": any(
                            term in context
                            for term in ("预算", "建议", "决策", "账号", "试用")
                        ),
                        "forbidden_degradation": [
                            "image_to_text_cards",
                            "diagram_to_bullets",
                            "table_to_summary_only",
                        ],
                    }
                )
    return assets
