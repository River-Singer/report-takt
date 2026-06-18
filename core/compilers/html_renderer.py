from __future__ import annotations

import html
from pathlib import Path
from typing import Any


def _css_color(value: str | None, fallback: str = "#0f172a") -> str:
    if not value:
        return fallback
    return value if value.startswith("#") else f"#{value}"


def _render_text(element: dict[str, Any]) -> str:
    style = element.get("style", {})
    text = html.escape(str(element.get("text", ""))).replace("\n", "<br>")
    font_px = style.get("font_px", 14)
    weight = 800 if style.get("bold") else 400
    align = style.get("align", "left")
    color = _css_color(style.get("color"))
    font_face = html.escape(str(style.get("font_face") or "Microsoft YaHei"))
    line_height = style.get("line_height", 1.35)
    return (
        f'<div class="el text-el" data-id="{element["element_id"]}" '
        f'style="left:{element["x"]}px;top:{element["y"]}px;width:{element["w"]}px;height:{element["h"]}px;'
        f"font-family:'{font_face}',sans-serif;font-size:{font_px}px;line-height:{line_height};font-weight:{weight};text-align:{align};color:{color};\">"
        f"{text}</div>"
    )


def _render_shape(element: dict[str, Any]) -> str:
    style = element.get("style", {})
    fill = _css_color(style.get("fill"), "#ffffff")
    line = _css_color(style.get("line"), "#cbd5e1")
    radius = style.get("radius_px", 8)
    return (
        f'<div class="el shape-el" data-id="{element["element_id"]}" '
        f'style="left:{element["x"]}px;top:{element["y"]}px;width:{element["w"]}px;height:{element["h"]}px;'
        f'background:{fill};border:1px solid {line};border-radius:{radius}px;"></div>'
    )


def _render_connector(element: dict[str, Any]) -> str:
    style = element.get("style", {})
    line = _css_color(style.get("line"), "#2563eb")
    dash = style.get("dash", "solid")
    border_style = "dashed" if dash in {"dash", "dashed", "sysDash"} else "solid"
    arrow = '<span class="arrow-head"></span>' if style.get("arrow") else ""
    return (
        f'<div class="el connector-el" data-id="{element["element_id"]}" '
        f'style="left:{element["x"]}px;top:{element["y"]}px;width:{max(element["w"], 1)}px;'
        f'border-top:{style.get("width", 2)}px {border_style} {line};">{arrow}</div>'
    )


def _render_svg_path(element: dict[str, Any]) -> str:
    style = element.get("style", {})
    line = _css_color(style.get("line"), "#2563eb")
    width = style.get("width", 2)
    dash = ' stroke-dasharray="8 6"' if style.get("dash") in {"dash", "dashed", "sysDash"} else ""
    marker_id = f'arrow-{html.escape(str(element["element_id"]))}'
    marker = (
        f'<defs><marker id="{marker_id}" markerWidth="8" markerHeight="8" '
        'refX="7" refY="4" orient="auto" markerUnits="strokeWidth">'
        f'<path d="M0,0 L8,4 L0,8 z" fill="{line}"/></marker></defs>'
        if style.get("arrow")
        else ""
    )
    marker_end = f' marker-end="url(#{marker_id})"' if style.get("arrow") else ""
    points = " ".join(
        f'{point["x"]},{point["y"]}' for point in element.get("points", [])
    )
    return (
        f'<svg class="el svg-path-el" data-id="{element["element_id"]}" '
        f'style="left:{element["x"]}px;top:{element["y"]}px;" '
        f'width="{element["w"]}" height="{element["h"]}" '
        f'viewBox="0 0 {element["w"]} {element["h"]}" overflow="visible">'
        f'{marker}<polyline points="{points}" fill="none" stroke="{line}" '
        f'stroke-width="{width}" stroke-linejoin="miter" stroke-linecap="square"'
        f'{dash}{marker_end}/></svg>'
    )


def _render_image(element: dict[str, Any]) -> str:
    style = element.get("style", {})
    fit = html.escape(str(style.get("fit", "cover")))
    src = str(element.get("src") or element.get("source_path") or "")
    if Path(src).is_absolute():
        src = Path(src).as_uri()
    return (
        f'<img class="el image-el" data-id="{element["element_id"]}" '
        f'src="{html.escape(src)}" alt="" '
        f'style="left:{element["x"]}px;top:{element["y"]}px;'
        f'width:{element["w"]}px;height:{element["h"]}px;'
        f'object-fit:{fit};"/>'
    )


def render_html(layout_ir: dict[str, Any]) -> str:
    slides = []
    for slide in layout_ir["slides"]:
        rendered = []
        for element in slide["elements"]:
            if element["type"] == "shape":
                rendered.append(_render_shape(element))
            elif element["type"] == "connector":
                rendered.append(_render_connector(element))
            elif element["type"] == "svg_path":
                rendered.append(_render_svg_path(element))
            elif element["type"] == "image":
                rendered.append(_render_image(element))
            else:
                rendered.append(_render_text(element))
        layout_id = html.escape(str(slide.get("template_layout_id", "")))
        layout_attr = f' data-layout="{layout_id}"' if layout_id else ""
        slides.append(f'<main class="slide" data-slide-id="{slide["slide_id"]}"{layout_attr}>{"".join(rendered)}</main>')

    template_id = html.escape(str(layout_ir.get("template_id", "baseline_default")))
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AI PPT Generator Preview</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 48px 0;
      background: #e2e8f0;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 48px;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
    }}
    .slide {{
      position: relative;
      width: {layout_ir["canvas_px"]["w"]}px;
      height: {layout_ir["canvas_px"]["h"]}px;
      background: white;
      overflow: hidden;
      box-shadow: 0 10px 30px rgba(0,0,0,0.08);
    }}
    .el {{ position: absolute; }}
    .text-el {{ line-height: 1.35; white-space: normal; overflow: hidden; }}
    .shape-el {{ z-index: 1; }}
    .connector-el {{ z-index: 2; height: 0; }}
    .svg-path-el {{ z-index: 2; overflow: visible; pointer-events: none; }}
    .image-el {{ z-index: 1; display: block; }}
    .text-el {{ z-index: 3; }}
    .arrow-head {{
      position: absolute;
      right: -2px;
      top: -6px;
      width: 0;
      height: 0;
      border-top: 6px solid transparent;
      border-bottom: 6px solid transparent;
      border-left: 10px solid #2563eb;
    }}
  </style>
</head>
<body data-template-id="{template_id}">
  {''.join(slides)}
</body>
</html>
"""
