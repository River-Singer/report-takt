from __future__ import annotations


_LAYOUT_NAMES = [
    ("SW01", "INDEX COVER", ["cover"], ["index", "title", "summary"]),
    ("SW02", "VERTICAL TIMELINE", ["roadmap", "implementation"], ["time", "process", "metric", "implementation_path"]),
    ("SW03", "SPLIT STATEMENT", ["summary", "section"], ["conclusion", "explanation"]),
    ("SW04", "SIX CELLS", ["portfolio", "challenge"], ["parallel_challenges", "portfolio", "six_cells"]),
    ("SW05", "THREE LAYERS", ["architecture"], ["hierarchy", "layers"]),
    ("SW06", "KPI TOWER", ["summary"], ["metric", "priority"]),
    ("SW07", "HORIZONTAL BAR", ["dataviz", "budget"], ["data_storytelling", "ranking", "budget", "insight_panel"]),
    ("SW08", "DUO COMPARE", ["decision"], ["comparison", "two_options"]),
    ("SW09", "DOT MATRIX STATEMENT", ["summary"], ["statement", "count"]),
    ("SW10", "SPLIT CLOSING", ["closing"], ["summary", "action"]),
    ("SW11", "HORIZONTAL TIMELINE", ["roadmap"], ["time", "milestone"]),
    ("SW12", "MANIFESTO BANNER", ["section"], ["statement"]),
    ("SW13", "THREE FORCES", ["strategy"], ["three_forces", "core_conclusion"]),
    ("SW14", "LOOP FORM", ["process"], ["cycle", "feedback"]),
    ("SW15", "MATRIX + STAT", ["portfolio"], ["matrix", "metric"]),
    ("SW16", "MULTI-CARD BRIEF", ["challenge", "evidence"], ["parallel_challenges", "business_domain_portfolio", "evidence_cards"]),
    ("SW17", "SYSTEM DIAGRAM", ["architecture"], ["system_relationship", "three_explanatory_dimensions"]),
    ("SW18", "WHY NOW", ["context"], ["cause_to_action", "metric", "urgency"]),
    ("SW19", "FOUR CARDS", ["summary"], ["four_equal_points"]),
    ("SW20", "KPI LEDGER", ["dataviz"], ["metric", "ledger"]),
    ("SW21", "TECH SPEC", ["architecture"], ["technical_spec", "metric", "matrix"]),
    ("SW22", "IMAGE HERO", ["evidence", "image"], ["image", "metric"]),
]


def _component_mix(layout_id: str) -> list[str]:
    return {
        "SW02": ["rich-title", "sa-timeline", "summary-card"],
        "SW07": ["rich-title", "dv-bar", "insight-panel", "source-note"],
        "SW16": ["rich-title", "sa-list"],
        "SW17": ["rich-title", "sa-relation", "three-column-explanation"],
    }.get(layout_id, ["rich-title", "sa-list"])


SWISS_RUNTIME_PACKAGE = {
    "manifest": {
        "schema_version": "1.0.0",
        "template_id": "swiss-theme",
        "template_name": "Swiss Theme",
        "layout_family": "SW01-SW22",
        "preview_html": "templates/distilled/swiss-theme/preview.html",
        "company_chrome_policy": "locked",
    },
    "design_tokens": {
        "schema_version": "1.0.0",
        "canvas_px": {"w": 1280, "h": 720},
        "colors": {
            "primary": "#002fa7",
            "primary_dark": "#001d6c",
            "accent": "#002fa7",
            "ink": "#0a0a0a",
            "body": "#303030",
            "muted": "#737373",
            "soft": "#f5f5f3",
            "border": "#cfcfcb",
            "border_light": "#e5e5e1",
            "slide": "#ffffff",
        },
        "typography": {
            "font_face": "Arial",
            "font_sans": "Arial",
            "font_num": "Arial",
            "h1_px": 36,
            "h2_px": 20,
            "body_px": 14,
            "note_px": 12,
        },
        "spacing": {"gutter_px": 24, "min_gap_px": 16},
        "radius_px": {"sm": 0, "md": 0, "lg": 0},
        "lines": {"hairline_px": 1, "divider_px": 1},
    },
    "registered_layouts": [
        {
            "layout_id": layout_id,
            "name": name,
            "page_roles": roles,
            "components": _component_mix(layout_id),
        }
        for layout_id, name, roles, _ in _LAYOUT_NAMES
    ],
    "topology_recipes": [
        {
            "recipe_id": layout_id,
            "name": name,
            "page_roles": roles,
            "semantic_primitives": semantics,
            "component_mix": _component_mix(layout_id),
            "composition_rationale": f"{name} uses a locked Swiss grid and explicit reading order.",
            "capacity": {"max_primary_components": 6},
            "fallback": ["split_slide"],
        }
        for layout_id, name, roles, semantics in _LAYOUT_NAMES
    ],
    "component_variants": {
        "schema_version": "1.0.0",
        "card": {"radius_px": 0, "shadow": "none", "line_width_px": 1},
        "connector": {"width_px": 1, "color_token": "ink"},
        "chart": {"gridline": "1px dashed", "max_accent_series": 1},
    },
    "image_slots": [
        {"slot_id": "swiss-hero-21x9", "aspect_ratio": "21:9", "fit": "cover", "allowed_layouts": ["SW22"]},
        {"slot_id": "swiss-evidence-16x10", "aspect_ratio": "16:10", "fit": "contain", "allowed_layouts": ["SW17", "SW22"]},
    ],
    "validation_rules": {
        "schema_version": "1.0.0",
        "company_chrome_locked": True,
        "body_canvas": "pure_white",
        "forbid_unregistered_layouts": True,
        "forbid_freeform_component_mix_in_strict_mode": True,
        "require_recipe_id": True,
        "max_accent_colors_per_slide": 1,
    },
}
