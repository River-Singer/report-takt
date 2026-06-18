#!/usr/bin/env python3
"""Validate clean, baseline-isomorphic distilled theme documents."""

from __future__ import annotations

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path


PROFILE_RULES = {
    "editorial-magazine": {
        "filename": "editorial_magazine_theme.html",
        "template_id": "editorial-magazine-theme",
        "template_name": "Editorial Magazine Theme",
        "layout_family": "EM01-EM10",
        "recipe_prefix": "EM",
        "recipe_count": 10,
        "required": [
            "Editorial Magazine Theme",
            "EM01-EM10",
            "--font-display",
            "theme-swatch-5",
            "电子杂志",
        ],
        "forbidden": ["Swiss Theme", "SW01-SW22"],
    },
    "swiss": {
        "filename": "swiss_theme.html",
        "template_id": "swiss-theme",
        "template_name": "Swiss Theme",
        "layout_family": "SW01-SW22",
        "recipe_prefix": "SW",
        "recipe_count": 22,
        "required": [
            "Swiss Theme",
            "SW01-SW22",
            "#002fa7",
            "#ffd500",
            "#c5e803",
            "#ff6b35",
            "瑞士主题",
        ],
        "forbidden": ["Editorial Magazine Theme", "EM01-EM10"],
    },
}

NOISE_PATTERNS = {
    "SOURCE_PROJECT": r"guizang",
    "SOURCE_STYLE_A": r"\bStyle\s*A\b|style-a",
    "SOURCE_STYLE_B": r"\bStyle\s*B\b|style-b",
    "SOURCE_TEMPLATE_PATH": r"template-swiss|assets/|references/",
    "PROVENANCE_SENTENCE": r"来源于|本模板只定义|不混入",
    "PROCESS_NOTE": r"上一版|本版修正|调试记录|中间状态|索引页|蒸馏验收|蒸馏过程|风格蒸馏",
    "INTERMEDIATE_INDEX": r"guizang_enterprise_distilled",
}

REQUIRED_CONTENT = [
    "PART 1",
    "PART 2",
    "PART 3",
    "PART 4",
    "sa-list",
    "sa-process",
    "sa-cycle",
    "sa-hierarchy",
    "sa-relation",
    "sa-matrix",
    "sa-pyramid",
    "sa-picture",
    "sa-timeline",
    "sa-table",
    "DataViz 01",
    "DataViz 02",
    "DataViz 03",
    "DataViz 04",
    "DataViz 05",
    "PPTX 对象映射",
    "enterprise-header",
    "enterprise-footer",
    "company_chrome",
    "Codex",
    "imagegen",
    "data-image-slot",
    "P0 企业外壳",
    "P1 baseline 结构",
    "P2 视觉参数",
    "P3 资产与交付",
    "1px dashed",
    "Topology Composition Grammar",
    "data-topology-composition-grammar",
    "data-distilled-dimension",
    "组合",
    "为什么",
    "适用",
    "容量 / 降级",
    "PPTX",
]

REQUIRED_DIMENSIONS = {
    "design-positioning",
    "title-text-hierarchy",
    "textbox-paragraph",
    "grid-margin-safe-area",
    "pptx-object-mapping",
    "typography-scale",
    "atomic-components",
    "grid-containers",
    "capacity-rules",
    "smartart-skeleton",
    "company-slide-chrome",
    "color-system",
    "information-architecture",
    "dataviz-tokens",
    "dataviz-table-mapping",
}


class StructureParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.signature: list[tuple[str, str]] = []
        self.section_labels: list[str] = []
        self.h2_texts: list[str] = []
        self._capture: tuple[str, str] | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        classes = values.get("class", "").split()
        if tag in {"h1", "h2"} or (tag == "div" and "section-label" in classes):
            class_value = values.get("class", "")
            self.signature.append((tag, class_value))
            self._capture = (tag, class_value)
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._capture and self._capture[0] == tag:
            text = " ".join("".join(self._buffer).split())
            if tag == "h2":
                self.h2_texts.append(text)
            elif tag == "div" and "section-label" in self._capture[1].split():
                self.section_labels.append(text)
            self._capture = None
            self._buffer = []


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def parse_structure(html: str) -> StructureParser:
    parser = StructureParser()
    parser.feed(html)
    return parser


def metrics(html: str) -> dict[str, int]:
    return {
        "section_label": len(re.findall(r'class="section-label"', html)),
        "spec_section": len(re.findall(r'class="spec-section"', html)),
        "h1": len(re.findall(r"<h1\b", html)),
        "h2": len(re.findall(r"<h2\b", html)),
        "slide_canvas": len(re.findall(r'class="slide-canvas"', html)),
        "smartart_slides": len(re.findall(r"SmartArt\s+\d{2}", html)),
        "dataviz_slides": len(re.findall(r"DataViz\s+\d{2}", html)),
        "data_layout": len(re.findall(r"data-layout=", html)),
        "data_image_slot": len(re.findall(r"data-image-slot", html)),
        "code_panels": len(re.findall(r'class="code-panel"', html)),
        "theme_rule_blocks": len(re.findall(r'data-distilled-dimension="', html)),
        "topology_recipes": len(re.findall(r'data-topology-recipe="', html)),
        "topology_rationales": len(re.findall(r'data-composition-rationale="', html)),
    }


def validate(baseline_path: Path, distilled_path: Path, profile: str) -> dict[str, object]:
    baseline = read(baseline_path)
    distilled = read(distilled_path)
    baseline_structure = parse_structure(baseline)
    distilled_structure = parse_structure(distilled)
    rule = PROFILE_RULES[profile]
    issues: list[dict[str, str]] = []

    if distilled_path.name != rule["filename"]:
        issues.append({
            "severity": "error",
            "code": "FILENAME_MISMATCH",
            "message": f"Expected filename {rule['filename']}, got {distilled_path.name}.",
        })

    identity_checks = {
        "template_id": f'data-template-id="{rule["template_id"]}"',
        "template_name": f'data-template-name="{rule["template_name"]}"',
        "layout_family": f'data-layout-family="{rule["layout_family"]}"',
        "title": f"<title>{rule['template_name']} — Enterprise Presentation UI Design System</title>",
    }
    for key, expected in identity_checks.items():
        if expected not in distilled:
            issues.append({
                "severity": "error",
                "code": f"IDENTITY_{key.upper()}_MISMATCH",
                "message": f"Missing or inconsistent identity marker: {expected}",
            })

    if distilled_structure.signature != baseline_structure.signature:
        issues.append({
            "severity": "error",
            "code": "STRUCTURE_SIGNATURE_MISMATCH",
            "message": "section-label/H1/H2 tag and class sequence must exactly match baseline.",
        })

    if distilled_structure.section_labels != baseline_structure.section_labels:
        issues.append({
            "severity": "error",
            "code": "PART_LABEL_MISMATCH",
            "message": "PART labels must exactly match baseline.",
        })

    if distilled_structure.h2_texts != baseline_structure.h2_texts:
        issues.append({
            "severity": "error",
            "code": "H2_CONTENT_MISMATCH",
            "message": "All baseline H2 sections and component headings must be retained.",
        })

    baseline_metrics = metrics(baseline)
    distilled_metrics = metrics(distilled)
    for key, baseline_value in baseline_metrics.items():
        if distilled_metrics[key] < baseline_value:
            issues.append({
                "severity": "error",
                "code": f"LOWER_{key.upper()}_COVERAGE",
                "message": f"{key}: baseline={baseline_value}, distilled={distilled_metrics[key]}",
            })

    for term in REQUIRED_CONTENT + rule["required"]:
        if term not in distilled:
            issues.append({
                "severity": "error",
                "code": "MISSING_REQUIRED_CONTENT",
                "message": f"Missing required content: {term}",
            })

    dimensions = set(re.findall(r'data-distilled-dimension="([^"]+)"', distilled))
    missing_dimensions = sorted(REQUIRED_DIMENSIONS - dimensions)
    if missing_dimensions:
        issues.append({
            "severity": "error",
            "code": "THEME_DIMENSION_COVERAGE_INCOMPLETE",
            "message": f"Missing distilled dimensions: {', '.join(missing_dimensions)}",
        })

    recipe_ids = re.findall(r'data-topology-recipe="([^"]+)"', distilled)
    expected_recipe_ids = [
        f"{rule['recipe_prefix']}{index:02d}"
        for index in range(1, int(rule["recipe_count"]) + 1)
    ]
    if recipe_ids != expected_recipe_ids:
        issues.append({
            "severity": "error",
            "code": "TOPOLOGY_RECIPE_REGISTRY_MISMATCH",
            "message": f"Expected ordered recipes {expected_recipe_ids}, got {recipe_ids}.",
        })

    recipe_field_patterns = {
        "component_mix": r'data-component-mix="[^"]+"',
        "composition_rationale": r'data-composition-rationale="[^"]+"',
        "use_when": r'data-use-when="[^"]+"',
        "capacity": r'data-capacity="[^"]+"',
        "fallback": r'data-fallback="[^"]+"',
        "pptx_mapping": r'data-pptx-mapping="[^"]+"',
    }
    for field, pattern in recipe_field_patterns.items():
        count = len(re.findall(pattern, distilled))
        if count != int(rule["recipe_count"]):
            issues.append({
                "severity": "error",
                "code": f"TOPOLOGY_RECIPE_{field.upper()}_INCOMPLETE",
                "message": f"Expected {rule['recipe_count']} {field} fields, got {count}.",
            })

    for label in ["主题决策", "为什么", "PPTX 落地", "容量 / 禁用"]:
        count = distilled.count(f"<b>{label}</b>")
        if count < len(REQUIRED_DIMENSIONS):
            issues.append({
                "severity": "error",
                "code": "THEME_RULE_DETAIL_INCOMPLETE",
                "message": f"Expected at least {len(REQUIRED_DIMENSIONS)} '{label}' entries, got {count}.",
            })

    slide_canvases = re.findall(
        r'<main class="slide-canvas".*?</main>',
        distilled,
        flags=re.DOTALL,
    )
    if any('class="theme-section-rule"' in slide for slide in slide_canvases):
        issues.append({
            "severity": "error",
            "code": "THEME_RULE_INSIDE_FIXED_SLIDE",
            "message": "Theme analysis rules must not be injected into fixed 16:9 slide examples.",
        })

    for term in rule["forbidden"]:
        if term in distilled:
            issues.append({
                "severity": "error",
                "code": "THEME_CROSS_CONTAMINATION",
                "message": f"Found content from another theme: {term}",
            })

    for code, pattern in NOISE_PATTERNS.items():
        match = re.search(pattern, distilled, flags=re.IGNORECASE)
        if match:
            issues.append({
                "severity": "error",
                "code": f"NOISE_{code}",
                "message": f"Found forbidden output noise: {match.group(0)}",
            })

    if re.search(r"<!--.*?-->|/\*.*?\*/", distilled, flags=re.DOTALL):
        issues.append({
            "severity": "error",
            "code": "OUTPUT_COMMENTS_NOT_STRIPPED",
            "message": "Final theme HTML must not contain provenance, version, or debug comments.",
        })

    passed = not any(issue["severity"] == "error" for issue in issues)
    return {
        "passed": passed,
        "profile": profile,
        "metrics": {"baseline": baseline_metrics, "distilled": distilled_metrics},
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a clean baseline-isomorphic theme document.")
    parser.add_argument("--profile", choices=sorted(PROFILE_RULES), required=True)
    parser.add_argument("baseline_html", type=Path)
    parser.add_argument("distilled_html", type=Path)
    args = parser.parse_args()

    result = validate(args.baseline_html, args.distilled_html, args.profile)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
