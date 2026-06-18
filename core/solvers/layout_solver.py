from __future__ import annotations

from typing import Any


def text_element(
    element_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    font_px: int = 14,
    color: str = "#0f172a",
    bold: bool = False,
    align: str = "left",
    is_chrome: bool = False,
    font_face: str | None = None,
) -> dict[str, Any]:
    return {
        "element_id": element_id,
        "type": "text",
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "text": text,
        "style": {
            "font_px": font_px,
            "font_pt": round(font_px * 0.75, 2),
            "color": color.lstrip("#"),
            "bold": bold,
            "align": align,
            "font_face": font_face,
        },
        "is_chrome": is_chrome,
    }


def shape_element(
    element_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    fill: str = "#ffffff",
    line: str = "#cbd5e1",
    radius_px: int = 8,
    is_chrome: bool = False,
    is_decoration: bool = True,
) -> dict[str, Any]:
    return {
        "element_id": element_id,
        "type": "shape",
        "shape": "rect",
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "style": {
            "fill": fill.lstrip("#"),
            "line": line.lstrip("#"),
            "radius_px": radius_px,
        },
        "is_chrome": is_chrome,
        "is_decoration": is_decoration,
    }


def line_element(
    element_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    color: str = "#2563eb",
    arrow: bool = False,
    is_chrome: bool = False,
    width: int = 2,
    dash: str = "solid",
) -> dict[str, Any]:
    return {
        "element_id": element_id,
        "type": "connector",
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "style": {"line": color.lstrip("#"), "width": width, "arrow": arrow, "dash": dash},
        "is_chrome": is_chrome,
        "is_decoration": True,
    }


def svg_path_element(
    element_id: str,
    points: list[tuple[int, int]],
    color: str = "#2563eb",
    width: int = 2,
    dash: str = "solid",
    arrow: bool = False,
) -> dict[str, Any]:
    min_x = min(point[0] for point in points)
    min_y = min(point[1] for point in points)
    max_x = max(point[0] for point in points)
    max_y = max(point[1] for point in points)
    return {
        "element_id": element_id,
        "type": "svg_path",
        "x": min_x,
        "y": min_y,
        "w": max(1, max_x - min_x),
        "h": max(1, max_y - min_y),
        "points": [
            {"x": point[0] - min_x, "y": point[1] - min_y}
            for point in points
        ],
        "style": {
            "line": color.lstrip("#"),
            "width": width,
            "dash": dash,
            "arrow": arrow,
            "fill": "none",
        },
        "is_chrome": False,
        "is_decoration": True,
        "safe_area_exempt": True,
    }


def image_element(
    element_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    src: str,
    source_path: str | None = None,
    fit: str = "cover",
    asset_id: str | None = None,
    asset_role: str | None = None,
    required_annotations: list[str] | None = None,
    asset_render_strategy: dict[str, Any] | None = None,
    original_pixel_width: int | None = None,
    original_pixel_height: int | None = None,
) -> dict[str, Any]:
    element = {
        "element_id": element_id,
        "type": "image",
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "src": src,
        "source_path": source_path or src,
        "style": {"fit": fit},
        "is_chrome": False,
        "is_decoration": False,
    }
    if asset_id:
        element["asset_id"] = asset_id
    if asset_role:
        element["asset_role"] = asset_role
    if required_annotations:
        element["required_annotations"] = required_annotations
    if asset_render_strategy:
        element["asset_render_strategy"] = asset_render_strategy
    if original_pixel_width:
        element["original_pixel_width"] = original_pixel_width
    if original_pixel_height:
        element["original_pixel_height"] = original_pixel_height
    return element


def _component(slide_ir: dict[str, Any], component_type: str) -> dict[str, Any]:
    for component in slide_ir["components"]:
        if component["component_type"] == component_type:
            return component
    raise KeyError(component_type)


def _chrome_elements(company_ir: dict[str, Any], brand_chrome_ir: dict[str, Any], page: int, slide_title: str) -> list[dict[str, Any]]:
    company = company_ir["company"]
    footer = brand_chrome_ir["footer"]
    classification = footer["classification"]
    confidentiality = footer["confidentiality"]
    page_number = footer["page_number"]
    company_brand = footer["company_brand_mark"]
    footer_text_color = "#2563eb"
    logo_color = "#777777"
    return [
        line_element("chrome-footer-divider", 32, footer["divider_y_px"], 1216, 0, "#9ca3af", is_chrome=True, width=1),
        text_element("chrome-classification", classification["x"], classification["y"], classification["w"], classification["h"], company["classification_label"], 10, footer_text_color, is_chrome=True),
        text_element("chrome-confidentiality", confidentiality["x"], confidentiality["y"], confidentiality["w"], confidentiality["h"], company["confidentiality_text"], 10, footer_text_color, is_chrome=True),
        text_element("chrome-page-number", page_number["x"], page_number["y"], page_number["w"], page_number["h"], str(page), 10, footer_text_color, False, page_number.get("align", "center"), is_chrome=True),
        text_element("chrome-brand", company_brand["x"], company_brand["y"], company_brand["w"], company_brand["h"], f"{company['company_cn']}\n{company['company_en']}", 10, logo_color, True, "right", is_chrome=True),
    ]


def _slide_head_elements(
    eyebrow: str,
    title: str,
    note: str,
    brand_chrome_ir: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    header = (brand_chrome_ir or {}).get("header", {
        "title_x_px": 56,
        "title_y_px": 76,
        "title_w_px": 1168,
        "eyebrow": {"x": 56, "y": 48, "w": 560, "h": 18},
        "note": {"x": 824, "y": 132, "w": 400, "h": 18, "align": "right"},
        "divider": {"y_px": 160, "width_px": 2, "color": "#0f172a"},
    })
    eyebrow_box = header["eyebrow"]
    note_box = header["note"]
    divider = header["divider"]
    elements = [
        text_element("title-eyebrow", eyebrow_box["x"], eyebrow_box["y"], eyebrow_box["w"], eyebrow_box["h"], eyebrow, 12, "#2563eb", True),
        text_element("title-main", header["title_x_px"], header["title_y_px"], header["title_w_px"], 44, title, 36, "#0f172a", True),
        text_element("title-note", note_box["x"], note_box["y"], note_box["w"], note_box["h"], note, 12, "#94a3b8", False, note_box.get("align", "right")),
        line_element("title-divider", header["title_x_px"], divider["y_px"], header["title_w_px"], 0, divider["color"], width=divider["width_px"]),
    ]
    for element in elements:
        element["metric_exempt"] = True
        element["safe_area_exempt"] = True
    return elements


def _template_tokens(deck_ir: dict[str, Any]) -> dict[str, Any]:
    return deck_ir.get("template", {}).get("design_tokens", {})


def _swiss_head_elements(
    title: str,
    layout_id: str,
    tokens: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
) -> list[dict[str, Any]]:
    colors = tokens.get("colors", {})
    typography = tokens.get("typography", {})
    ink = colors.get("ink", "#0a0a0a")
    primary = colors.get("primary", "#002fa7")
    muted = colors.get("muted", "#737373")
    font = typography.get("font_face", "Arial")
    short_layout_id = layout_id.split("/", 1)[0].strip()
    header = brand_chrome_ir["header"]
    eyebrow_box = header["eyebrow"]
    note_box = header["note"]
    divider = header["divider"]
    elements = [
        text_element(
            "title-eyebrow",
            eyebrow_box["x"], eyebrow_box["y"], eyebrow_box["w"], eyebrow_box["h"],
            "MANAGEMENT BRIEF", 12, primary, True, font_face=font,
        ),
        text_element(
            "title-main",
            header["title_x_px"], header["title_y_px"], header["title_w_px"], 44,
            title, 34, ink, True, font_face=font,
        ),
        text_element(
            "title-note",
            note_box["x"], note_box["y"], note_box["w"], note_box["h"],
            "DECISION SUPPORT", 12, muted, True, note_box.get("align", "right"), font_face=font,
        ),
        line_element(
            "title-divider",
            header["title_x_px"], divider["y_px"], header["title_w_px"], 0,
            divider["color"], width=divider["width_px"],
        ),
    ]
    for element in elements:
        element["metric_exempt"] = True
        element["safe_area_exempt"] = True
        if element["element_id"] == "title-main":
            element["style"]["line_height"] = 1.2
    return elements


def _component_content(component: dict[str, Any]) -> dict[str, Any]:
    content = component.get("content")
    return content if isinstance(content, dict) else component


def _render_badge_row(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    items = _component_content(component).get("items", [])
    if not isinstance(items, list):
        return
    gap = 10
    badge_w = max(92, min(150, (w - gap * max(0, len(items) - 1)) // max(1, len(items))))
    for index, item in enumerate(items[:7], start=1):
        bx = x + (index - 1) * (badge_w + gap)
        elements.append(
            shape_element(
                f"{prefix}-badge-bg-{index}",
                bx,
                y,
                badge_w,
                h,
                colors.get("surface", "#f8fafc"),
                colors.get("border", "#cbd5e1"),
                0,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-badge-{index}",
                bx + 8,
                y + 7,
                badge_w - 16,
                max(16, h - 12),
                str(item),
                12,
                colors.get("ink", "#0f172a"),
                True,
                "center",
            )
        )


def _asset_ref(
    slide_ir: dict[str, Any],
    asset_id: str | None,
) -> dict[str, Any] | None:
    for asset in slide_ir.get("visual_asset_refs", []):
        if asset_id and asset.get("asset_id") != asset_id:
            continue
        if asset.get("status") == "completed" and (
            asset.get("delivery_path") or asset.get("resolved_path")
        ):
            return asset
    return None


def _render_image_panel(
    elements: list[dict[str, Any]],
    slide_ir: dict[str, Any],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    content = _component_content(component)
    asset = _asset_ref(slide_ir, content.get("asset_id"))
    elements.append(
        shape_element(
            f"{prefix}-frame",
            x,
            y,
            w,
            h,
            "#ffffff",
            colors.get("border", "#cbd5e1"),
            0,
        )
    )
    if asset:
        strategy = asset.get("asset_render_strategy", {})
        if not isinstance(strategy, dict):
            strategy = {}
        annotation_required = bool(
            strategy.get("annotation_required")
            or asset.get("required_annotations")
        )
        annotation_h = (
            46 if annotation_required and h >= 240 else 0
        )
        image_h = max(80, h - 16 - annotation_h)
        elements.append(
            image_element(
                f"{prefix}-image",
                x + 8,
                y + 8,
                w - 16,
                image_h,
                src=asset.get("delivery_path") or asset["resolved_path"],
                source_path=asset["resolved_path"],
                fit=(
                    "cover"
                    if strategy.get("strategy") == "crop_annotate"
                    else content.get("fit")
                    or asset.get("fit", "contain")
                ),
                asset_id=asset.get("asset_id"),
                asset_role=asset.get("recommended_role"),
                required_annotations=asset.get(
                    "required_annotations", []
                ),
                asset_render_strategy=strategy,
                original_pixel_width=int(
                    asset.get("pixel_width", 0) or 0
                ),
                original_pixel_height=int(
                    asset.get("pixel_height", 0) or 0
                ),
            )
        )
        if annotation_required:
            annotation_y = y + 8 + image_h
            elements.append(
                shape_element(
                    f"{prefix}-annotation-bg",
                    x + 8,
                    annotation_y,
                    w - 16,
                    annotation_h,
                    colors.get("surface", "#f8fafc"),
                    colors.get("border", "#cbd5e1"),
                    0,
                )
            )
            annotation = text_element(
                f"{prefix}-annotation-text",
                x + 20,
                annotation_y + 10,
                w - 40,
                annotation_h - 16,
                "重点标注｜保留原始证据，突出与本页判断直接相关的信息",
                12,
                colors.get("body", "#475569"),
                True,
            )
            annotation["asset_id"] = asset.get("asset_id")
            elements.append(annotation)
    else:
        elements.append(
            text_element(
                f"{prefix}-missing",
                x + 24,
                y + h // 2 - 16,
                w - 48,
                32,
                "MAIN EVIDENCE ASSET MISSING",
                16,
                colors.get("muted", "#64748b"),
                True,
                "center",
            )
        )


def _render_metric_grid(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    metrics = _component_content(component).get("metrics", [])
    if not isinstance(metrics, list) or not metrics:
        return
    variant = str(component.get("variant", "dashboard-tile"))
    cols = 3 if len(metrics) >= 3 else len(metrics)
    rows = (len(metrics) + cols - 1) // cols
    gap = 8
    card_w = (w - gap * (cols - 1)) // cols
    card_h = (h - gap * (rows - 1)) // rows
    for index, metric in enumerate(metrics[:6], start=1):
        row, col = divmod(index - 1, cols)
        mx = x + col * (card_w + gap)
        my = y + row * (card_h + gap)
        label = str(metric.get("label", "")) if isinstance(metric, dict) else ""
        value = str(metric.get("value", metric)) if isinstance(metric, dict) else str(metric)
        elements.append(
            shape_element(
                f"{prefix}-metric-bg-{index}",
                mx,
                my,
                card_w,
                card_h,
                (
                    "#eef4ff"
                    if variant == "soft-blue-card"
                    else colors.get("surface", "#f8fafc")
                ),
                (
                    colors.get("primary", "#2563eb")
                    if variant == "icon-metric-card"
                    else colors.get("border", "#cbd5e1")
                ),
                0,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-metric-value-{index}",
                mx + 12,
                my + 16,
                card_w - 24,
                34,
                value,
                24,
                colors.get("primary", "#2563eb"),
                True,
                "center",
            )
        )
        elements.append(
            text_element(
                f"{prefix}-metric-label-{index}",
                mx + 10,
                my + card_h - 32,
                card_w - 20,
                20,
                label,
                12,
                colors.get("body", "#475569"),
                False,
                "center",
            )
        )


def _render_insight_cards(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    content = _component_content(component)
    items = content.get("items", [])
    if not isinstance(items, list):
        items = []
    count = max(1, min(4, len(items)))
    variant = str(component.get("variant", "left-blue-rule"))
    gap = 10
    card_h = (h - gap * (count - 1)) // count
    for index, item in enumerate(items[:count], start=1):
        cy = y + (index - 1) * (card_h + gap)
        text = (
            f"{item.get('title', '')}：{item.get('body', '')}"
            if isinstance(item, dict)
            else str(item)
        )
        elements.append(
            shape_element(
                f"{prefix}-insight-bg-{index}",
                x,
                cy,
                w,
                card_h,
                (
                    "#fff4f2"
                    if variant == "risk-warning-card"
                    else "#eef4ff"
                    if variant in {
                        "recommendation-card",
                        "soft-callout-card",
                    }
                    else "#ffffff"
                ),
                (
                    "#dc2626"
                    if variant == "risk-warning-card"
                    else colors.get("primary", "#2563eb")
                    if variant == "recommendation-card"
                    else colors.get("border", "#cbd5e1")
                ),
                0,
            )
        )
        if variant in {
            "left-blue-rule",
            "risk-warning-card",
            "recommendation-card",
        }:
            rule_color = (
                "#dc2626"
                if variant == "risk-warning-card"
                else colors.get("primary", "#2563eb")
            )
            elements.append(
                shape_element(
                    f"{prefix}-insight-rule-{index}",
                    x,
                    cy,
                    5,
                    card_h,
                    rule_color,
                    rule_color,
                    0,
                )
            )
        elements.append(
            text_element(
                f"{prefix}-insight-{index}",
                x + 18,
                cy + 14,
                w - 32,
                max(28, card_h - 24),
                text,
                13,
                colors.get("body", "#475569"),
                index == 1,
            )
        )


def _render_takeaway(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    text = str(_component_content(component).get("text", ""))
    variant = str(component.get("variant", "decision-strip"))
    elements.append(
        shape_element(
            f"{prefix}-bg",
            x,
            y,
            w,
            h,
            (
                "#eef4ff"
                if variant == "decision-strip"
                else colors.get("surface", "#f8fafc")
            ),
            colors.get("primary", "#2563eb"),
            0,
        )
    )
    elements.append(
        shape_element(
            f"{prefix}-rule",
            x,
            y,
            8,
            h,
            colors.get("primary", "#2563eb"),
            colors.get("primary", "#2563eb"),
            0,
        )
    )
    elements.append(
        text_element(
            f"{prefix}-text",
            x + 24,
            y + 13,
            w - 48,
            h - 20,
            text,
            16,
            colors.get("ink", "#0f172a"),
            True,
        )
    )


def _render_matrix(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    cells = _component_content(component).get("cells", [])
    if not isinstance(cells, list) or not cells:
        return
    cols = 3 if len(cells) > 4 else 2
    rows = (len(cells) + cols - 1) // cols
    gap = 12
    card_w = (w - gap * (cols - 1)) // cols
    card_h = (h - gap * (rows - 1)) // rows
    for index, cell in enumerate(cells[:6], start=1):
        row, col = divmod(index - 1, cols)
        cx = x + col * (card_w + gap)
        cy = y + row * (card_h + gap)
        title = str(cell.get("title", f"要点 {index}"))
        body = str(cell.get("body", ""))
        recommended = any(
            term in f"{title}{body}" for term in ("推荐", "3,000", "融合")
        )
        border = (
            colors.get("primary", "#2563eb")
            if recommended
            else colors.get("border", "#cbd5e1")
        )
        elements.append(
            shape_element(
                f"{prefix}-cell-bg-{index}",
                cx,
                cy,
                card_w,
                card_h,
                "#ffffff",
                border,
                0,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-cell-title-{index}",
                cx + 18,
                cy + 18,
                card_w - 36,
                26,
                title,
                17,
                (
                    colors.get("primary", "#2563eb")
                    if recommended
                    else colors.get("ink", "#0f172a")
                ),
                True,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-cell-body-{index}",
                cx + 18,
                cy + 56,
                card_w - 36,
                max(36, card_h - 72),
                body,
                13,
                colors.get("body", "#475569"),
            )
        )


def _render_relation_map(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    nodes = _component_content(component).get("nodes", [])
    if not isinstance(nodes, list) or not nodes:
        return
    if component.get("variant") == "expanded-visual":
        elements.append(
            shape_element(
                f"{prefix}-panel",
                x,
                y,
                w,
                h,
                colors.get("surface", "#f8fafc"),
                colors.get("border", "#cbd5e1"),
                0,
            )
        )
    if h < 240:
        count = min(4, len(nodes))
        gap = 12
        node_w = (w - gap * (count - 1)) // count
        node_h = min(84, h - 36)
        node_y = y + (h - node_h) // 2
        for index, node in enumerate(nodes[:count], start=1):
            nx = x + (index - 1) * (node_w + gap)
            if index > 1:
                elements.append(
                    line_element(
                        f"{prefix}-connector-{index - 1}",
                        nx - gap + 2,
                        node_y + node_h // 2,
                        gap - 4,
                        0,
                        colors.get("primary", "#2563eb"),
                        True,
                        width=2,
                    )
                )
            elements.append(
                shape_element(
                    f"{prefix}-node-{index}",
                    nx,
                    node_y,
                    node_w,
                    node_h,
                    (
                        colors.get("primary", "#2563eb")
                        if index == 1
                        else "#ffffff"
                    ),
                    colors.get("primary", "#2563eb"),
                    0,
                )
            )
            elements.append(
                text_element(
                    f"{prefix}-node-text-{index}",
                    nx + 10,
                    node_y + 20,
                    node_w - 20,
                    node_h - 32,
                    str(node.get("label", "")),
                    12,
                    (
                        "#ffffff"
                        if index == 1
                        else colors.get("ink", "#0f172a")
                    ),
                    True,
                    "center",
                )
            )
        return
    center_x = x + w // 2
    center_y = y + h // 2
    center_w = min(180, w // 3)
    center_h = 72
    positions = [
        (x + 18, y + 22),
        (x + w - 198, y + 22),
        (x + 18, y + h - 94),
        (x + w - 198, y + h - 94),
    ]
    center_label = str(nodes[0].get("label", "核心"))
    elements.append(
        shape_element(
            f"{prefix}-node-center",
            center_x - center_w // 2,
            center_y - center_h // 2,
            center_w,
            center_h,
            colors.get("primary", "#2563eb"),
            colors.get("primary", "#2563eb"),
            0,
        )
    )
    elements.append(
        text_element(
            f"{prefix}-node-center-text",
            center_x - center_w // 2 + 12,
            center_y - 16,
            center_w - 24,
            32,
            center_label,
            15,
            "#ffffff",
            True,
            "center",
        )
    )
    for index, node in enumerate(nodes[1:5], start=1):
        nx, ny = positions[index - 1]
        nw, nh = 180, 72
        elements.append(
            svg_path_element(
                f"{prefix}-connector-{index}",
                [(center_x, center_y), (nx + nw // 2, ny + nh // 2)],
                colors.get("primary", "#2563eb"),
                2,
                "solid",
                True,
            )
        )
        elements.append(
            shape_element(
                f"{prefix}-node-{index}",
                nx,
                ny,
                nw,
                nh,
                "#ffffff",
                colors.get("border", "#cbd5e1"),
                0,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-node-text-{index}",
                nx + 12,
                ny + 18,
                nw - 24,
                38,
                str(node.get("label", "")),
                13,
                colors.get("ink", "#0f172a"),
                True,
                "center",
            )
        )


def _render_process_lanes(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    content = _component_content(component)
    tracks = content.get("tracks", [])
    milestones = content.get("milestones", [])
    if component.get("variant") == "expanded-visual":
        elements.append(
            shape_element(
                f"{prefix}-panel",
                x,
                y,
                w,
                h,
                colors.get("surface", "#f8fafc"),
                colors.get("border", "#cbd5e1"),
                0,
            )
        )
    lane_h = 108
    for index, track in enumerate(tracks[:2], start=1):
        ly = y + 28 + (index - 1) * 190
        lane_color = (
            colors.get("primary", "#2563eb") if index == 1 else "#12b8b0"
        )
        elements.append(
            text_element(
                f"{prefix}-lane-label-{index}",
                x,
                ly,
                220,
                28,
                str(track.get("label", "")),
                17,
                lane_color,
                True,
            )
        )
        elements.append(
            line_element(
                f"{prefix}-lane-{index}",
                x + 220,
                ly + 14,
                w - 240,
                0,
                lane_color,
                True,
                width=6,
            )
        )
        items = track.get("items", [])
        for item_index, item in enumerate(items[:3], start=1):
            ix = x + 230 + (item_index - 1) * ((w - 260) // 3)
            elements.append(
                shape_element(
                    f"{prefix}-lane-card-{index}-{item_index}",
                    ix,
                    ly + 38,
                    (w - 290) // 3,
                    lane_h,
                    "#ffffff",
                    lane_color,
                    0,
                )
            )
            elements.append(
                text_element(
                    f"{prefix}-lane-text-{index}-{item_index}",
                    ix + 12,
                    ly + 74,
                    (w - 290) // 3 - 24,
                    38,
                    str(item),
                    14,
                    colors.get("ink", "#0f172a"),
                    True,
                    "center",
                )
            )
    for index, milestone in enumerate(milestones[:3], start=1):
        mx = x + 250 + (index - 1) * ((w - 300) // 3)
        elements.append(
            text_element(
                f"{prefix}-milestone-{index}",
                mx,
                y + h // 2 - 10,
                150,
                24,
                f"{index}  {milestone}",
                12,
                colors.get("body", "#475569"),
                True,
                "center",
            )
        )


def _render_funnel(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    metrics = _component_content(component).get("metrics", [])
    if not isinstance(metrics, list):
        return
    bar_h = max(48, (h - 40) // max(1, len(metrics[:5])))
    for index, metric in enumerate(metrics[:5], start=1):
        shrink = (index - 1) * 34
        bx = x + shrink // 2
        by = y + (index - 1) * bar_h
        bw = max(160, w - shrink)
        elements.append(
            shape_element(
                f"{prefix}-bar-{index}",
                bx,
                by,
                bw,
                bar_h - 8,
                (
                    colors.get("primary", "#2563eb")
                    if index == len(metrics[:5])
                    else colors.get("surface", "#f8fafc")
                ),
                colors.get("border", "#cbd5e1"),
                0,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-bar-text-{index}",
                bx + 16,
                by + 14,
                bw - 32,
                24,
                f"{metric.get('label', '')}  {metric.get('value', '')}",
                14,
                (
                    "#ffffff"
                    if index == len(metrics[:5])
                    else colors.get("ink", "#0f172a")
                ),
                True,
                "center",
            )
        )


def _render_loop(
    elements: list[dict[str, Any]],
    component: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    colors: dict[str, Any],
) -> None:
    steps = _component_content(component).get("steps", [])
    if not isinstance(steps, list) or not steps:
        return
    size = min(150, max(96, w // 3))
    positions = [
        (x + w // 2 - size // 2, y + 20),
        (x + w - size - 20, y + h // 2 - 38),
        (x + w // 2 - size // 2, y + h - 96),
        (x + 20, y + h // 2 - 38),
    ]
    centers = []
    for index, step in enumerate(steps[:4], start=1):
        sx, sy = positions[index - 1]
        centers.append((sx + size // 2, sy + 36))
        elements.append(
            shape_element(
                f"{prefix}-step-{index}",
                sx,
                sy,
                size,
                72,
                "#ffffff",
                colors.get("primary", "#2563eb"),
                0,
            )
        )
        elements.append(
            text_element(
                f"{prefix}-step-text-{index}",
                sx + 10,
                sy + 22,
                size - 20,
                28,
                str(step),
                14,
                colors.get("ink", "#0f172a"),
                True,
                "center",
            )
        )
    for index in range(len(centers)):
        start = centers[index]
        end = centers[(index + 1) % len(centers)]
        elements.append(
            svg_path_element(
                f"{prefix}-loop-connector-{index + 1}",
                [start, end],
                colors.get("primary", "#2563eb"),
                2,
                "solid",
                True,
            )
        )


def solve_b2b_composite_page(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens.get("colors", {})
    title_component = next(
        (
            item
            for item in slide_ir.get("components", [])
            if item.get("component_type") == "rich-title"
        ),
        {},
    )
    title = str(
        title_component.get("title")
        or _component_content(title_component).get("title")
        or slide_ir.get("title", "")
    )
    layout_id = slide_ir.get("recipe_id") or slide_ir.get(
        "template_layout_id", "B2B"
    )
    elements = _chrome_elements(
        company_ir, brand_chrome_ir, page, title
    )
    elements.extend(
        _swiss_head_elements(
            title,
            layout_id,
            tokens,
            brand_chrome_ir,
        )
    )
    for index, component in enumerate(
        [
            item
            for item in slide_ir.get("components", [])
            if item.get("component_type") != "rich-title"
        ],
        start=1,
    ):
        x, y, w, h = _component_bounds(slide_ir, component, index - 1)
        prefix = f"b2b-{page}-{index}"
        component_type = component.get("component_type")
        if component_type == "badge-row":
            _render_badge_row(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "image-panel":
            _render_image_panel(
                elements, slide_ir, component, x, y, w, h, prefix, colors
            )
        elif component_type == "metric-grid":
            _render_metric_grid(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "insight-cards":
            _render_insight_cards(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "management-takeaway":
            _render_takeaway(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "matrix":
            _render_matrix(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "relation-map":
            _render_relation_map(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "process-lanes":
            _render_process_lanes(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "funnel":
            _render_funnel(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type == "loop":
            _render_loop(
                elements, component, x, y, w, h, prefix, colors
            )
        elif component_type in {"timeline", "sa-timeline"}:
            _render_process_component(
                elements, component, x, y, w, h, prefix
            )
        elif component_type in {"table", "sa-table"}:
            _render_table_component(
                elements, component, x, y, w, h, prefix
            )
        elif component_type in {"summary-card", "sa-card"}:
            _render_card_component(
                elements, component, x, y, w, h, prefix
            )
        else:
            _render_list_component(
                elements, component, x, y, w, h, prefix
            )
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": layout_id,
        "recipe_id": layout_id,
        "page_number": page,
        "title": title,
        "elements": elements,
    }


def _mark_metric_exempt(elements: list[dict[str, Any]], prefixes: tuple[str, ...]) -> None:
    for element in elements:
        if element["element_id"].startswith(prefixes):
            element["metric_exempt"] = True


def _content_strings(value: Any) -> list[str]:
    strings: list[str] = []
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned:
            strings.append(cleaned)
    elif isinstance(value, list):
        for item in value:
            strings.extend(_content_strings(item))
    elif isinstance(value, dict):
        for key in ("title", "label", "value", "positioning", "desc", "description", "text"):
            if key in value:
                strings.extend(_content_strings(value[key]))
        for key in ("items", "tags", "metrics", "steps"):
            if key in value:
                strings.extend(_content_strings(value[key]))
    return strings


def _content_items(content: dict[str, Any]) -> list[str]:
    items = content.get("items") or content.get("steps") or content.get("metrics") or content.get("tags") or []
    if not isinstance(items, list):
        return []
    result = []
    for item in items:
        if isinstance(item, dict):
            label = str(item.get("label") or item.get("title") or "").strip()
            value = str(item.get("value") or item.get("desc") or item.get("text") or "").strip()
            text = f"{label}：{value}" if label and value else label or value
        else:
            text = str(item).strip()
        if text:
            result.append(text)
    return result


def _style_color(style: dict[str, Any], key: str, default: str) -> str:
    value = style.get(key)
    if value is None:
        alias = {
            "bg": "bg_color",
            "border": "border_color",
            "accent": "accent_color",
        }.get(key)
        value = style.get(alias) if alias else None
    return str(value) if value else default


def _zone_bounds(slide_ir: dict[str, Any], zone_id: str | None) -> dict[str, int] | None:
    for zone in slide_ir.get("zones", []):
        if zone.get("zone_id") == zone_id and isinstance(zone.get("bounds"), dict):
            bounds = zone["bounds"]
            return {
                "x": int(bounds.get("x", 56)),
                "y": int(bounds.get("y", 184)),
                "w": int(bounds.get("w", 300)),
                "h": int(bounds.get("h", 240)),
            }
    return None


def _component_bounds(slide_ir: dict[str, Any], component: dict[str, Any], index: int) -> tuple[int, int, int, int]:
    zone = _zone_bounds(slide_ir, component.get("zone_id"))
    bounds = component.get("bounds") if isinstance(component.get("bounds"), dict) else {}
    if zone:
        raw_x = int(bounds.get("x", 0))
        raw_y = int(bounds.get("y", 0))
        if raw_x >= 56 or raw_y >= 94:
            x = raw_x
            y = raw_y
        else:
            x = zone["x"] + raw_x
            y = zone["y"] + raw_y
        w = int(bounds.get("w", zone["w"]))
        h = int(bounds.get("h", zone["h"]))
    elif bounds:
        x = int(bounds.get("x", 56))
        y = int(bounds.get("y", 184))
        w = int(bounds.get("w", 560))
        h = int(bounds.get("h", 220))
    else:
        cols = 2
        gap = 24
        w = 560
        h = 220
        x = 56 + (index % cols) * (w + gap)
        y = 184 + (index // cols) * (h + gap)
    x = max(56, min(x, 1224 - max(w, 1)))
    y = max(176, min(y, 666 - max(h, 1)))
    w = max(80, min(w, 1224 - x))
    h = max(48, min(h, 666 - y))
    return x, y, w, h


def _add_bullet_list(
    elements: list[dict[str, Any]],
    prefix: str,
    items: list[str],
    x: int,
    y: int,
    w: int,
    max_items: int,
    color: str = "#475569",
    bullet_color: str = "#2563eb",
) -> None:
    row_h = 42 if max_items <= 4 else 36
    for idx, item in enumerate(items[:max_items], start=1):
        item_y = y + (idx - 1) * row_h
        elements.append(shape_element(f"{prefix}-dot-{idx}", x, item_y + 7, 8, 8, bullet_color, bullet_color, 4))
        elements.append(text_element(f"{prefix}-item-{idx}", x + 20, item_y, w - 20, max(18, row_h - 10), item, 13, color))


def _render_list_component(elements: list[dict[str, Any]], component: dict[str, Any], x: int, y: int, w: int, h: int, prefix: str) -> None:
    content = component.get("content", {}) if isinstance(component.get("content"), dict) else {}
    style = component.get("style", {}) if isinstance(component.get("style"), dict) else {}
    title = str(content.get("title") or component.get("component_type") or "要点")
    fill = _style_color(style, "bg", "#ffffff")
    line = _style_color(style, "border", "#cbd5e1")
    accent = _style_color(style, "accent", _style_color(style, "bullet_color", "#2563eb"))
    elements.append(shape_element(f"{prefix}-bg", x, y, w, h, fill, line))
    elements.append(shape_element(f"{prefix}-accent", x, y, 5, h, accent, accent, 0))
    elements.append(text_element(f"{prefix}-title", x + 22, y + 20, w - 44, 26, title, 18, "#0f172a", True))
    items = _content_items(content)
    if not items:
        items = _content_strings(content)[1:]
    _add_bullet_list(elements, prefix, items, x + 24, y + 64, w - 48, max(2, min(8, (h - 82) // 30)), bullet_color=accent)


def _render_card_component(elements: list[dict[str, Any]], component: dict[str, Any], x: int, y: int, w: int, h: int, prefix: str) -> None:
    content = component.get("content", {}) if isinstance(component.get("content"), dict) else {}
    style = component.get("style", {}) if isinstance(component.get("style"), dict) else {}
    title = str(content.get("title") or "摘要")
    fill = _style_color(style, "bg", "#f8fafc")
    line = _style_color(style, "border", "#cbd5e1")
    elements.append(shape_element(f"{prefix}-bg", x, y, w, h, fill, line))
    if h < 100:
        items = _content_items(content) or _content_strings(content)[1:]
        compact_text = " · ".join(items[:3])
        elements.append(
            text_element(
                f"{prefix}-compact",
                x + 20,
                y + 16,
                w - 40,
                h - 28,
                f"{title}｜{compact_text}",
                13,
                "#0f172a",
                True,
            )
        )
        return
    elements.append(text_element(f"{prefix}-title", x + 24, y + 22, w - 48, 28, title, 20, "#0f172a", True))
    metrics = content.get("metrics")
    if isinstance(metrics, list) and metrics:
        col_w = max(120, (w - 64) // max(1, len(metrics[:3])))
        for idx, metric in enumerate(metrics[:3], start=1):
            mx = x + 24 + (idx - 1) * col_w
            label = str(metric.get("label", "")) if isinstance(metric, dict) else ""
            value = str(metric.get("value", metric)) if isinstance(metric, dict) else str(metric)
            elements.append(text_element(f"{prefix}-metric-label-{idx}", mx, y + 72, col_w - 16, 20, label, 12, "#64748b"))
            elements.append(text_element(f"{prefix}-metric-value-{idx}", mx, y + 100, col_w - 16, 44, value, 24, "#2563eb", True))
    else:
        _add_bullet_list(elements, prefix, _content_items(content) or _content_strings(content)[1:], x + 24, y + 72, w - 48, max(2, min(8, (h - 90) // 30)))


def _render_domain_card(elements: list[dict[str, Any]], component: dict[str, Any], x: int, y: int, w: int, h: int, prefix: str) -> None:
    content = component.get("content", {}) if isinstance(component.get("content"), dict) else {}
    style = component.get("style", {}) if isinstance(component.get("style"), dict) else {}
    accent = _style_color(style, "accent", "#2563eb")
    elements.append(shape_element(f"{prefix}-bg", x, y, w, h, _style_color(style, "bg", "#ffffff"), _style_color(style, "border", "#cbd5e1")))
    elements.append(shape_element(f"{prefix}-rule", x + 24, y + 26, w - 48, 4, accent, accent, 0))
    elements.append(text_element(f"{prefix}-title", x + 24, y + 52, w - 48, 34, str(content.get("title", "领域")), 22, accent, True))
    positioning = content.get("positioning") or content.get("subtitle") or ""
    value = content.get("value") or content.get("body") or ""
    elements.append(text_element(f"{prefix}-positioning", x + 24, y + 104, w - 48, 64, str(positioning), 17, "#0f172a", True))
    elements.append(text_element(f"{prefix}-value", x + 24, y + 184, w - 48, 78, str(value), 13, "#475569"))
    tags = content.get("tags", [])
    if isinstance(tags, list):
        for idx, tag in enumerate(tags[:3], start=1):
            tx = x + 24 + (idx - 1) * 86
            elements.append(shape_element(f"{prefix}-tag-bg-{idx}", tx, y + h - 56, 72, 24, "#eff6ff", "#dbeafe", 4))
            elements.append(text_element(f"{prefix}-tag-{idx}", tx + 8, y + h - 52, 56, 14, str(tag), 12, "#2563eb", True, "center"))


def _render_process_component(elements: list[dict[str, Any]], component: dict[str, Any], x: int, y: int, w: int, h: int, prefix: str) -> None:
    content = component.get("content", {}) if isinstance(component.get("content"), dict) else {}
    steps = content.get("steps") if isinstance(content.get("steps"), list) else []
    count = max(1, min(5, len(steps)))
    if not steps:
        steps = [{"label": item, "desc": ""} for item in _content_items(content)[:count]]
    if w < 520:
        gap = 10
        available_h = h - 58
        step_h = max(76, (available_h - gap * (count - 1)) // count)
        elements.append(text_element(f"{prefix}-title", x, y + 8, w, 30, str(content.get("title", "阶段路径")), 20, "#0f172a", True))
        for idx, step in enumerate(steps[:count], start=1):
            sy = y + 48 + (idx - 1) * (step_h + gap)
            label = str(step.get("label", f"步骤{idx}")) if isinstance(step, dict) else str(step)
            desc = str(step.get("desc", "")) if isinstance(step, dict) else ""
            elements.append(shape_element(f"{prefix}-node-{idx}", x, sy, w, step_h, "#f8fafc", "#cbd5e1"))
            elements.append(text_element(f"{prefix}-num-{idx}", x + 16, sy + 14, 44, 26, f"0{idx}", 18, "#2563eb", True))
            elements.append(text_element(f"{prefix}-label-{idx}", x + 68, sy + 12, w - 84, 20, label, 15, "#0f172a", True))
            elements.append(text_element(f"{prefix}-desc-{idx}", x + 68, sy + 44, w - 84, max(22, step_h - 52), desc, 12, "#475569"))
        return
    node_w = max(132, int((w - 24 * (count - 1)) / count))
    node_h = min(180, h - 80)
    node_y = y + 82
    elements.append(text_element(f"{prefix}-title", x, y + 12, w, 34, str(content.get("title", "阶段路径")), 22, "#0f172a", True))
    for idx, step in enumerate(steps[:count], start=1):
        nx = x + (idx - 1) * (node_w + 24)
        label = str(step.get("label", f"步骤{idx}")) if isinstance(step, dict) else str(step)
        desc = str(step.get("desc", "")) if isinstance(step, dict) else ""
        elements.append(shape_element(f"{prefix}-node-{idx}", nx, node_y, node_w, node_h, "#f8fafc", "#cbd5e1"))
        elements.append(text_element(f"{prefix}-num-{idx}", nx + 18, node_y + 18, 42, 32, f"0{idx}", 22, "#2563eb", True))
        elements.append(text_element(f"{prefix}-label-{idx}", nx + 18, node_y + 66, node_w - 36, 28, label, 17, "#0f172a", True))
        elements.append(text_element(f"{prefix}-desc-{idx}", nx + 18, node_y + 108, node_w - 36, 46, desc, 12, "#475569"))
        if idx < count:
            elements.append(line_element(f"{prefix}-arrow-{idx}", nx + node_w + 4, node_y + node_h // 2, 16, 0, "#cbd5e1", arrow=True, width=2))


def _render_table_component(elements: list[dict[str, Any]], component: dict[str, Any], x: int, y: int, w: int, h: int, prefix: str) -> None:
    content = component.get("content", {}) if isinstance(component.get("content"), dict) else {}
    headers = content.get("headers") if isinstance(content.get("headers"), list) else []
    rows = content.get("rows") if isinstance(content.get("rows"), list) else []
    if not headers and rows and isinstance(rows[0], list):
        headers = [f"列{i}" for i in range(1, len(rows[0]) + 1)]
    cols = max(1, len(headers))
    table_y = y + 48
    row_h = max(30, min(42, (h - 72) // max(2, len(rows) + 1)))
    col_w = w // cols
    elements.append(shape_element(f"{prefix}-bg", x, y, w, h, "#ffffff", "#cbd5e1"))
    elements.append(text_element(f"{prefix}-title", x + 20, y + 14, w - 40, 24, str(content.get("title", "数据表")), 18, "#0f172a", True))
    for c_idx, header in enumerate(headers[:cols], start=1):
        cx = x + (c_idx - 1) * col_w
        elements.append(shape_element(f"{prefix}-header-{c_idx}", cx, table_y, col_w, row_h, "#f8fafc", "#e2e8f0", 0))
        elements.append(text_element(f"{prefix}-header-text-{c_idx}", cx + 8, table_y + 5, col_w - 16, row_h - 10, str(header), 12, "#475569", True, "center"))
    for r_idx, row in enumerate(rows[: max(1, (h - 72) // row_h - 1)], start=1):
        if not isinstance(row, list):
            continue
        ry = table_y + r_idx * row_h
        for c_idx, cell in enumerate(row[:cols], start=1):
            cx = x + (c_idx - 1) * col_w
            elements.append(shape_element(f"{prefix}-cell-{r_idx}-{c_idx}", cx, ry, col_w, row_h, "#ffffff", "#e2e8f0", 0))
            elements.append(text_element(f"{prefix}-cell-text-{r_idx}-{c_idx}", cx + 8, ry + 5, col_w - 16, row_h - 10, str(cell), 12, "#0f172a", c_idx == cols, "center"))


def _render_text_box_component(elements: list[dict[str, Any]], component: dict[str, Any], x: int, y: int, w: int, h: int, prefix: str) -> None:
    content = component.get("content", {}) if isinstance(component.get("content"), dict) else {}
    raw_bounds = component.get("bounds", {}) if isinstance(component.get("bounds"), dict) else {}
    raw_y = int(raw_bounds.get("y", y))
    raw_font_px = int(content.get("font_px", 12) or 12)
    if raw_y < 164 or raw_font_px >= 28:
        return
    font_px = max(12, raw_font_px)
    color = str(content.get("color") or "#64748b")
    text_h = max(16, min(h, int(font_px * 1.6)))
    safe_y = min(y, 676 - text_h)
    elements.append(text_element(f"{prefix}-text", x, safe_y, w, text_h, str(content.get("text", "")), font_px, color, bool(content.get("bold")), str(content.get("align", "left"))))


def solve_ai_component_slide(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
) -> dict[str, Any]:
    title = slide_ir.get("title", "专家生成页面")
    components = slide_ir.get("components", [])
    component_types = " / ".join(sorted({str(c.get("component_type", "component")).upper() for c in components[:3]}))
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, str(title))
    elements.extend(_slide_head_elements(
        f"AI EXPERT {page:02d}",
        str(title),
        f"API 专家组生成 · {component_types}"[:42],
    ))
    for idx, component in enumerate(components, start=1):
        if not isinstance(component, dict):
            continue
        x, y, w, h = _component_bounds(slide_ir, component, idx - 1)
        prefix = f"ai-{page}-{idx}"
        component_type = component.get("component_type")
        if component_type in {"sa-list", "checklist"}:
            _render_list_component(elements, component, x, y, w, h, prefix)
        elif component_type in {"sa-card", "summary-card"}:
            _render_card_component(elements, component, x, y, w, h, prefix)
        elif component_type == "domain-card":
            _render_domain_card(elements, component, x, y, w, h, prefix)
        elif component_type in {"sa-process", "sa-timeline"}:
            _render_process_component(elements, component, x, y, w, h, prefix)
        elif component_type in {"sa-table", "table"}:
            _render_table_component(elements, component, x, y, w, h, prefix)
        elif component_type == "text_box":
            _render_text_box_component(elements, component, x, y, w, h, prefix)
        else:
            _render_list_component(elements, component, x, y, w, h, prefix)
    _mark_metric_exempt(elements, ("title-",))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": slide_ir.get("template_layout_id", "E03-EXEC-SUMMARY"),
        "page_number": page,
        "title": str(title),
        "elements": elements,
    }


def solve_business_challenge_5col(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
) -> dict[str, Any]:
    title = _component(slide_ir, "rich-title")
    cards = _component(slide_ir, "sa-list")["items"]
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, "AI 协同办公挑战识别")
    elements.extend(_slide_head_elements(
        "SMARTART 01 / SA-LIST",
        title["title"],
        "适用：挑战分类、方案对比、并列要素 · 最大5列 · 单格≤80字",
    ))

    card_w, card_h, gap = 220, 386, 16
    card_y = 202
    fills = ["#eff6ff", "#f8fafc", "#f0fdf4", "#fff7ed", "#f8fafc"]
    title_colors = ["#1d4ed8", "#0f172a", "#047857", "#c2410c", "#0f172a"]
    for idx, card in enumerate(cards[:5], start=1):
        x = 56 + (idx - 1) * (card_w + gap)
        elements.append(shape_element(f"challenge-card-{idx}", x, card_y, card_w, card_h, fills[idx - 1], "#cbd5e1"))
        elements.append(text_element(f"challenge-index-{idx}", x + 20, card_y + 22, 34, 32, f"0{idx}", 24, title_colors[idx - 1], True))
        elements.append(text_element(f"challenge-title-{idx}", x + 20, card_y + 72, card_w - 40, 28, card["title"], 18, title_colors[idx - 1], True))
        elements.append(text_element(f"challenge-body-{idx}", x + 20, card_y + 118, card_w - 40, 168, card["body"], 13, "#475569"))
        elements.append(shape_element(f"challenge-rule-{idx}", x + 20, card_y + 316, card_w - 40, 4, title_colors[idx - 1], title_colors[idx - 1], 0))
        elements.append(text_element(f"challenge-tag-{idx}", x + 20, card_y + 336, card_w - 40, 20, "需纳入推进约束", 12, "#64748b", True))

    _mark_metric_exempt(elements, ("title-",))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": slide_ir.get("template_layout_id", "E05-FIVE-CARDS"),
        "page_number": page,
        "title": title["title"],
        "elements": elements,
    }


def solve_method_to_implementation_slide(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
) -> dict[str, Any]:
    title = _component(slide_ir, "rich-title")
    source = _component(slide_ir, "source-band")
    checklist = _component(slide_ir, "checklist")
    arrow = _component(slide_ir, "dv-arrow")
    matrix = _component(slide_ir, "sa-matrix")
    conclusion = _component(slide_ir, "conclusion-bar")

    elements = _chrome_elements(company_ir, brand_chrome_ir, page, "AI 协同办公推进方法")
    elements.extend(_slide_head_elements(
        "SMARTART 02 / METHOD-TO-IMPLEMENTATION",
        title["title"],
        "适用：方法论到实施路径 · 多组件拼装 · 左右结构 + 连接箭头",
    ))

    elements.append(shape_element("source-bg", 56, 184, 1168, 44, "#f8fafc", "#cbd5e1"))
    elements.append(text_element("source-label", 76, 197, 80, 18, source["label"], 13, "#2563eb", True))
    elements.append(text_element("source-text", 172, 197, 1012, 18, source["text"], 13, "#475569"))

    left_x, top_y, left_w, panel_h = 56, 252, 430, 318
    elements.append(shape_element("checklist-bg", left_x, top_y, left_w, panel_h, "#ffffff", "#cbd5e1"))
    elements.append(text_element("checklist-title", left_x + 24, top_y + 22, left_w - 48, 24, checklist["title"], 20, "#0f172a", True))
    y = top_y + 66
    for idx, item in enumerate(checklist["items"], start=1):
        elements.append(shape_element(f"check-dot-{idx}", left_x + 24, y + 2, 20, 20, "#dbeafe", "#dbeafe", 4))
        elements.append(text_element(f"check-index-{idx}", left_x + 28, y + 3, 12, 14, str(idx), 12, "#2563eb", True, "center"))
        elements.append(text_element(f"check-text-{idx}", left_x + 56, y, left_w - 80, 36, item, 13, "#475569"))
        y += 46

    elements.append(text_element("arrow-label", 502, 360, 86, 36, arrow["label"], 13, "#2563eb", True, "center"))
    elements.append(line_element("flow-arrow", 506, 404, 84, 0, "#2563eb", arrow=True))

    matrix_x, matrix_y, matrix_w, matrix_h = 604, 252, 620, 318
    elements.append(shape_element("matrix-bg", matrix_x, matrix_y, matrix_w, matrix_h, "#ffffff", "#cbd5e1"))
    elements.append(text_element("matrix-title", matrix_x + 24, matrix_y + 22, matrix_w - 48, 24, matrix["title"], 20, "#0f172a", True))
    cell_w, cell_h = 278, 104
    positions = [
        (matrix_x + 24, matrix_y + 66),
        (matrix_x + 318, matrix_y + 66),
        (matrix_x + 24, matrix_y + 190),
        (matrix_x + 318, matrix_y + 190),
    ]
    colors = ["#eff6ff", "#f0fdf4", "#fff7ed", "#f8fafc"]
    title_colors = ["#1d4ed8", "#047857", "#c2410c", "#0f172a"]
    for idx, (cell, (x, y_pos)) in enumerate(zip(matrix["cells"], positions), start=1):
        elements.append(shape_element(f"matrix-cell-{idx}", x, y_pos, cell_w, cell_h, colors[idx - 1], "#cbd5e1"))
        elements.append(text_element(f"matrix-cell-title-{idx}", x + 16, y_pos + 14, cell_w - 32, 22, cell["title"], 16, title_colors[idx - 1], True))
        elements.append(text_element(f"matrix-cell-body-{idx}", x + 16, y_pos + 44, cell_w - 32, 42, cell["body"], 12, "#475569"))

    elements.append(shape_element("conclusion-bg", 56, 598, 1168, 52, "#0f172a", "#0f172a"))
    elements.append(text_element("conclusion-text", 80, 613, 1120, 22, conclusion["text"], 15, "#ffffff", True))
    _mark_metric_exempt(elements, ("title-", "source-", "conclusion-"))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": slide_ir.get("template_layout_id", "E06-METHOD-PATH"),
        "page_number": page,
        "title": title["title"],
        "elements": elements,
    }


def solve_dataviz_insight_page(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
) -> dict[str, Any]:
    title = _component(slide_ir, "rich-title")
    chart = _component(slide_ir, "dv-bar")
    insight = _component(slide_ir, "insight-panel")
    source = _component(slide_ir, "source-note")
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, "AI 协同办公数据洞察")
    elements.extend(_slide_head_elements(
        "DATAVIZ 01 / DV-BAR",
        title["title"],
        "适用：分类对比、年度预算、支出测算 · ≤8类 · 数据标签可选",
    ))

    chart_x, chart_y, chart_w, chart_h = 56, 188, 740, 372
    elements.append(shape_element("chart-bg", chart_x, chart_y, chart_w, chart_h, "#ffffff", "#cbd5e1"))
    elements.append(text_element("chart-title", chart_x + 24, chart_y + 20, chart_w - 48, 44, chart["title"], 18, "#0f172a", True))
    elements.append(text_element("chart-unit", chart_x + chart_w - 180, chart_y + 72, 144, 18, chart["unit"], 12, "#64748b", False, "right"))
    plot_x, plot_y, plot_w, plot_h = chart_x + 74, chart_y + 106, chart_w - 120, 200
    for idx, rate in enumerate([0.25, 0.5, 0.75], start=1):
        y = int(plot_y + plot_h * (1 - rate))
        elements.append(line_element(f"chart-grid-{idx}", plot_x, y, plot_w, 0, "#e2e8f0", width=1, dash="dash"))
    max_value = max(item["value"] for item in chart["data"])
    bar_w = 84
    gap = 62
    for idx, item in enumerate(chart["data"], start=1):
        x = plot_x + 38 + (idx - 1) * (bar_w + gap)
        h = int(plot_h * item["value"] / max_value)
        y = plot_y + plot_h - h
        fill = "#2563eb" if idx in (2, 3) else "#94a3b8"
        elements.append(shape_element(f"chart-bar-{idx}", x, y, bar_w, h, fill, fill, 0))
        elements.append(text_element(f"chart-value-{idx}", x, y - 24, bar_w, 18, str(item["value"]), 13, "#0f172a", True, "center"))
        elements.append(text_element(f"chart-label-{idx}", x - 20, plot_y + plot_h + 18, bar_w + 40, 18, item["label"], 12, "#475569", False, "center"))
    elements.append(text_element("chart-footnote", chart_x + 24, chart_y + 356, chart_w - 48, 18, "注：指数为示例测算，用于验证图表组件、单位和来源链路。", 12, "#64748b"))

    panel_x, panel_y, panel_w, panel_h = 824, 184, 400, 376
    elements.append(shape_element("insight-bg", panel_x, panel_y, panel_w, panel_h, "#f8fafc", "#cbd5e1"))
    elements.append(text_element("insight-title", panel_x + 24, panel_y + 24, panel_w - 48, 24, insight["title"], 20, "#0f172a", True))
    y = panel_y + 72
    for idx, item in enumerate(insight["items"], start=1):
        elements.append(shape_element(f"insight-dot-{idx}", panel_x + 24, y + 3, 8, 8, "#2563eb", "#2563eb", 4))
        elements.append(text_element(f"insight-text-{idx}", panel_x + 48, y, panel_w - 76, 46, item, 13, "#475569"))
        y += 78
    elements.append(shape_element("source-note-bg", 56, 590, 1168, 46, "#f8fafc", "#e2e8f0"))
    elements.append(text_element("source-note-text", 76, 604, 1128, 18, f"来源：{source['text']}", 12, "#64748b"))

    _mark_metric_exempt(elements, ("title-", "source-note-"))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": slide_ir.get("template_layout_id", "E08-BUDGET-BAR"),
        "page_number": page,
        "title": title["title"],
        "elements": elements,
    }


def solve_swiss_multi_card_brief(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens["colors"]
    font = tokens["typography"]["font_face"]
    title = _component(slide_ir, "rich-title")
    cards = _component(slide_ir, "sa-list")["items"]
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, title["title"])
    elements.extend(_swiss_head_elements(title["title"], "SW16 / MULTI-CARD BRIEF", tokens, brand_chrome_ir))
    gap = 16
    card_w = 373
    card_h = 190
    for idx in range(6):
        row, col = divmod(idx, 3)
        x = 56 + col * (card_w + gap)
        y = 184 + row * (card_h + gap)
        card = cards[idx] if idx < len(cards) else {
            "title": "管理结论",
            "body": "五类约束需要进入同一推进机制，并由统一治理规则协调。",
        }
        elements.append(shape_element(
            f"swiss-card-{idx + 1}", x, y, card_w, card_h,
            "#ffffff", colors["border"], 0,
        ))
        elements.append(text_element(
            f"swiss-index-{idx + 1}", x + 18, y + 16, 48, 22,
            f"{idx + 1:02d}", 13, colors["primary"], True, font_face=font,
        ))
        elements.append(line_element(
            f"swiss-rule-{idx + 1}", x + 18, y + 48, card_w - 36, 0,
            colors["border_light"], width=1,
        ))
        elements.append(text_element(
            f"swiss-title-{idx + 1}", x + 18, y + 66, card_w - 36, 28,
            card["title"], 18, colors["ink"], True, font_face=font,
        ))
        elements.append(text_element(
            f"swiss-body-{idx + 1}", x + 18, y + 106, card_w - 36, 62,
            card["body"], 13, colors["body"], font_face=font,
        ))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": "SW16",
        "recipe_id": "SW16",
        "page_number": page,
        "title": title["title"],
        "elements": elements,
    }


def solve_swiss_vertical_timeline(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens["colors"]
    font = tokens["typography"]["font_face"]
    title = _component(slide_ir, "rich-title")
    timeline = _component(slide_ir, "sa-timeline")
    summary = _component(slide_ir, "summary-card")
    steps = timeline["steps"][:4]
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, title["title"])
    elements.extend(_swiss_head_elements(title["title"], "SW02 / VERTICAL TIMELINE", tokens, brand_chrome_ir))
    axis_x = 114
    elements.append(svg_path_element(
        "swiss-timeline-axis-svg",
        [(axis_x, 198), (axis_x, 582)],
        colors["ink"],
        width=1,
    ))
    for idx, step in enumerate(steps, start=1):
        y = 190 + (idx - 1) * 98
        elements.append(shape_element(f"swiss-node-{idx}", axis_x - 7, y + 8, 14, 14, colors["primary"], colors["primary"], 0))
        elements.append(text_element(f"swiss-step-num-{idx}", 144, y, 48, 24, f"0{idx}", 15, colors["primary"], True, font_face=font))
        elements.append(text_element(f"swiss-step-title-{idx}", 204, y, 300, 26, step["label"], 18, colors["ink"], True, font_face=font))
        elements.append(text_element(f"swiss-step-body-{idx}", 204, y + 38, 470, 42, step["desc"], 13, colors["body"], font_face=font))
        elements.append(line_element(f"swiss-step-rule-{idx}", 144, y + 82, 530, 0, colors["border_light"], width=1))
    elements.append(shape_element("swiss-summary-panel", 720, 184, 504, 398, "#ffffff", colors["border"], 0))
    elements.append(svg_path_element(
        "swiss-timeline-to-summary-svg",
        [(674, 386), (698, 386), (698, 250), (720, 250)],
        colors["primary"],
        width=2,
        arrow=True,
    ))
    elements.append(text_element("swiss-summary-title", 744, 208, 456, 28, summary["title"], 20, colors["ink"], True, font_face=font))
    for idx, item in enumerate(summary["items"][:4], start=1):
        y = 264 + (idx - 1) * 72
        elements.append(text_element(f"swiss-summary-index-{idx}", 744, y, 40, 22, f"{idx:02d}", 13, colors["primary"], True, font_face=font))
        elements.append(text_element(f"swiss-summary-item-{idx}", 800, y, 376, 48, item, 13, colors["body"], font_face=font))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": "SW02",
        "recipe_id": "SW02",
        "page_number": page,
        "title": title["title"],
        "elements": elements,
    }


def solve_swiss_horizontal_bar(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens["colors"]
    font = tokens["typography"]["font_face"]
    title = _component(slide_ir, "rich-title")
    chart = _component(slide_ir, "dv-bar")
    insight = _component(slide_ir, "insight-panel")
    source = _component(slide_ir, "source-note")
    data = chart["data"][:6]
    max_value = max(float(item["value"]) for item in data) or 1
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, title["title"])
    elements.extend(_swiss_head_elements(title["title"], "SW07 / HORIZONTAL BAR", tokens, brand_chrome_ir))
    elements.append(text_element("swiss-chart-unit", 56, 184, 720, 20, chart["unit"], 12, colors["muted"], font_face=font))
    for idx, item in enumerate(data, start=1):
        y = 214 + (idx - 1) * 78
        elements.append(text_element(f"swiss-bar-label-{idx}", 56, y, 170, 22, item["label"], 13, colors["ink"], True, font_face=font))
        elements.append(line_element(f"swiss-bar-grid-{idx}", 240, y + 28, 536, 0, colors["border_light"], width=1, dash="dash"))
        bar_w = int(500 * float(item["value"]) / max_value)
        elements.append(shape_element(f"swiss-bar-{idx}", 240, y + 10, bar_w, 28, colors["primary"], colors["primary"], 0))
        elements.append(text_element(f"swiss-bar-value-{idx}", 750, y + 8, 70, 24, str(item["value"]), 14, colors["ink"], True, "right", font_face=font))
    elements.append(shape_element("swiss-insight-panel", 848, 184, 376, 390, "#ffffff", colors["border"], 0))
    elements.append(text_element("swiss-insight-title", 872, 208, 328, 28, insight["title"], 20, colors["ink"], True, font_face=font))
    for idx, item in enumerate(insight["items"][:3], start=1):
        y = 272 + (idx - 1) * 92
        elements.append(text_element(f"swiss-insight-index-{idx}", 872, y, 40, 22, f"{idx:02d}", 13, colors["primary"], True, font_face=font))
        elements.append(text_element(f"swiss-insight-text-{idx}", 924, y, 264, 62, item, 13, colors["body"], font_face=font))
    elements.append(text_element("swiss-source", 56, 624, 1168, 18, f"来源：{source['text']}", 12, colors["muted"], font_face=font))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": "SW07",
        "recipe_id": "SW07",
        "page_number": page,
        "title": title["title"],
        "elements": elements,
    }


def solve_swiss_system_diagram(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens["colors"]
    font = tokens["typography"]["font_face"]
    title_component = next(
        (
            item
            for item in slide_ir.get("components", [])
            if item.get("component_type") == "rich-title"
        ),
        {},
    )
    relation = next(
        (
            item
            for item in slide_ir.get("components", [])
            if item.get("component_type") == "sa-relation"
        ),
        {},
    )
    title = str(title_component.get("title") or slide_ir.get("title") or "系统关系")
    raw_nodes = relation.get("nodes") or relation.get("items") or []
    labels = []
    for item in raw_nodes[:5]:
        if isinstance(item, dict):
            labels.append(str(item.get("label") or item.get("title") or "节点"))
        else:
            labels.append(str(item))
    while len(labels) < 5:
        labels.append(["业务入口", "AI 能力", "知识与数据", "治理控制", "执行反馈"][len(labels)])

    elements = _chrome_elements(
        company_ir, brand_chrome_ir, page, title
    )
    elements.extend(
        _swiss_head_elements(
            title,
            "SW17 / SYSTEM DIAGRAM",
            tokens,
            brand_chrome_ir,
        )
    )
    center = (640, 365)
    node_specs = [
        (120, 235, 230, 92),
        (120, 445, 230, 92),
        (525, 310, 230, 112),
        (930, 235, 230, 92),
        (930, 445, 230, 92),
    ]
    connection_points = [
        [(350, 281), (470, 281), (470, 350), (525, 350)],
        [(350, 491), (470, 491), (470, 382), (525, 382)],
        [(755, 350), (810, 350), (810, 281), (930, 281)],
        [(755, 382), (810, 382), (810, 491), (930, 491)],
    ]
    for idx, points in enumerate(connection_points, start=1):
        elements.append(
            svg_path_element(
                f"swiss-system-connector-svg-{idx}",
                points,
                colors["primary"] if idx in {1, 3} else colors["ink"],
                width=2,
                arrow=True,
            )
        )
    for idx, ((x, y, w, h), label) in enumerate(
        zip(node_specs, labels),
        start=1,
    ):
        is_center = idx == 3
        fill = colors["primary"] if is_center else "#ffffff"
        text_color = "#ffffff" if is_center else colors["ink"]
        elements.append(
            shape_element(
                f"swiss-system-node-{idx}",
                x,
                y,
                w,
                h,
                fill,
                colors["primary"] if is_center else colors["border"],
                0,
            )
        )
        elements.append(
            text_element(
                f"swiss-system-index-{idx}",
                x + 18,
                y + 16,
                36,
                18,
                f"0{idx}",
                12,
                "#ffffff" if is_center else colors["primary"],
                True,
                font_face=font,
            )
        )
        elements.append(
            text_element(
                f"swiss-system-label-{idx}",
                x + 18,
                y + 43,
                w - 36,
                34,
                label,
                18 if is_center else 16,
                text_color,
                True,
                "center" if is_center else "left",
                font_face=font,
            )
        )
    elements.append(
        text_element(
            "swiss-system-caption",
            56,
            596,
            1168,
            30,
            "HTML 使用 SVG 路径表达关系；PPTX 使用可编辑原生节点与连接线。",
            12,
            colors["muted"],
            font_face=font,
        )
    )
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": "SW17",
        "recipe_id": "SW17",
        "page_number": page,
        "title": title,
        "elements": elements,
        "topology_metrics": {
            "node_count": len(node_specs),
            "connector_count": len(connection_points),
            "svg_path_count": len(connection_points),
        },
    }


def solve_swiss_image_hero(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens["colors"]
    font = tokens["typography"]["font_face"]
    title_component = next(
        (
            item
            for item in slide_ir.get("components", [])
            if item.get("component_type") == "rich-title"
        ),
        {},
    )
    title = str(
        title_component.get("title")
        or slide_ir.get("title")
        or "Image Hero"
    )
    asset = next(
        (
            item
            for item in slide_ir.get("visual_asset_refs", [])
            if item.get("status") == "completed"
            and (item.get("delivery_path") or item.get("resolved_path"))
        ),
        None,
    )
    elements = _chrome_elements(
        company_ir, brand_chrome_ir, page, title
    )
    elements.extend(
        _swiss_head_elements(
            title,
            "SW22 / IMAGE HERO",
            tokens,
            brand_chrome_ir,
        )
    )
    if asset:
        elements.append(
            image_element(
                "swiss-hero-image",
                56,
                184,
                1168,
                360,
                src=asset.get("delivery_path") or asset["resolved_path"],
                source_path=asset["resolved_path"],
                fit=asset.get("fit", "cover"),
                asset_id=asset.get("asset_id"),
                asset_role=asset.get("recommended_role"),
                required_annotations=asset.get(
                    "required_annotations", []
                ),
                asset_render_strategy=asset.get(
                    "asset_render_strategy", {}
                ),
                original_pixel_width=int(
                    asset.get("pixel_width", 0) or 0
                ),
                original_pixel_height=int(
                    asset.get("pixel_height", 0) or 0
                ),
            )
        )
    else:
        elements.append(
            shape_element(
                "swiss-hero-placeholder",
                56,
                184,
                1168,
                360,
                "#f4f4f1",
                colors["border"],
                0,
            )
        )
        elements.append(
            text_element(
                "swiss-hero-placeholder-text",
                80,
                330,
                1120,
                36,
                "IMAGE ASSET PENDING",
                22,
                colors["muted"],
                True,
                "center",
                font_face=font,
            )
        )
    elements.append(
        text_element(
            "swiss-hero-caption",
            56,
            570,
            1168,
            30,
            slide_ir.get("message", title),
            13,
            colors["body"],
            font_face=font,
        )
    )
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": "SW22",
        "recipe_id": "SW22",
        "page_number": page,
        "title": title,
        "elements": elements,
    }


def solve_swiss_generic_recipe(
    slide_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
    page: int,
    tokens: dict[str, Any],
) -> dict[str, Any]:
    colors = tokens["colors"]
    font = tokens["typography"]["font_face"]
    layout_id = slide_ir.get("recipe_id") or slide_ir.get("template_layout_id", "SW")
    title_component = next(
        (item for item in slide_ir.get("components", []) if item.get("component_type") == "rich-title"),
        {},
    )
    title = str(title_component.get("title") or slide_ir.get("title") or "Swiss Theme")
    content_components = [
        item for item in slide_ir.get("components", [])
        if item.get("component_type") != "rich-title"
    ]
    elements = _chrome_elements(company_ir, brand_chrome_ir, page, title)
    elements.extend(_swiss_head_elements(title, layout_id, tokens, brand_chrome_ir))
    gap = 24
    count = max(1, len(content_components))
    cols = 2 if count > 1 else 1
    rows = (count + cols - 1) // cols
    card_w = int((1168 - gap * (cols - 1)) / cols)
    card_h = int((430 - gap * (rows - 1)) / rows)
    for idx, component in enumerate(content_components, start=1):
        row, col = divmod(idx - 1, cols)
        x = 56 + col * (card_w + gap)
        y = 184 + row * (card_h + gap)
        content = component.get("content") if isinstance(component.get("content"), dict) else component
        heading = str(content.get("title") or component.get("component_type", "Component"))
        strings = _content_items(content) or _content_strings(content)
        elements.append(shape_element(f"swiss-generic-card-{idx}", x, y, card_w, card_h, "#ffffff", colors["border"], 0))
        elements.append(text_element(f"swiss-generic-index-{idx}", x + 20, y + 18, 48, 20, f"{idx:02d}", 12, colors["primary"], True, font_face=font))
        elements.append(text_element(f"swiss-generic-title-{idx}", x + 20, y + 52, card_w - 40, 28, heading, 18, colors["ink"], True, font_face=font))
        for item_idx, item in enumerate(strings[:5], start=1):
            elements.append(text_element(
                f"swiss-generic-item-{idx}-{item_idx}",
                x + 20,
                y + 92 + (item_idx - 1) * 36,
                card_w - 40,
                28,
                item,
                13,
                colors["body"],
                font_face=font,
            ))
    return {
        "slide_id": slide_ir["slide_id"],
        "template_layout_id": layout_id,
        "recipe_id": layout_id,
        "page_number": page,
        "title": title,
        "elements": elements,
    }


def solve_deck_layout(
    component_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
) -> dict[str, Any]:
    template_id = component_ir.get("template", {}).get("template_id", "baseline_default")
    tokens = _template_tokens(component_ir)
    solvers = {
        "business_challenge_5col": solve_business_challenge_5col,
        "method_to_implementation": solve_method_to_implementation_slide,
        "dataviz_insight_page": solve_dataviz_insight_page,
    }
    slides = []
    for page, slide_ir in enumerate(component_ir["slides"], start=1):
        if template_id == "swiss-theme":
            layout_id = (
                slide_ir.get("recipe_id")
                or slide_ir.get("template_layout_id", "")
            )
            if str(layout_id).startswith("B2B"):
                slides.append(
                    solve_b2b_composite_page(
                        slide_ir,
                        company_ir,
                        brand_chrome_ir,
                        page,
                        tokens,
                    )
                )
                continue
            swiss_solvers = {
                "SW16": solve_swiss_multi_card_brief,
                "SW02": solve_swiss_vertical_timeline,
                "SW07": solve_swiss_horizontal_bar,
                "SW17": solve_swiss_system_diagram,
                "SW22": solve_swiss_image_hero,
            }
            swiss_solver = swiss_solvers.get(layout_id)
            swiss_solver = swiss_solver or solve_swiss_generic_recipe
            slides.append(swiss_solver(slide_ir, company_ir, brand_chrome_ir, page, tokens))
            continue
        solver = solvers.get(slide_ir["slide_id"])
        if solver is None:
            slides.append(solve_ai_component_slide(slide_ir, company_ir, brand_chrome_ir, page))
        else:
            slides.append(solver(slide_ir, company_ir, brand_chrome_ir, page))

    return {
        "schema_version": "1.0.0",
        "canvas_px": brand_chrome_ir["canvas_px"],
        "safe_area": brand_chrome_ir["content_safe_area_px"],
        "min_gap_px": 8,
        "template_id": template_id,
        "design_tokens": tokens,
        "slides": slides,
    }


def solve_method_to_implementation(
    component_ir: dict[str, Any],
    company_ir: dict[str, Any],
    brand_chrome_ir: dict[str, Any],
) -> dict[str, Any]:
    """Backward-compatible wrapper for the original single-slide MVP."""

    if "slides" in component_ir:
        return solve_deck_layout(component_ir, company_ir, brand_chrome_ir)
    return solve_deck_layout(
        {
            "schema_version": "1.0.0",
            "deck_id": "single-slide",
            "slides": [component_ir],
        },
        company_ir,
        brand_chrome_ir,
    )
