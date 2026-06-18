from __future__ import annotations

import re
from typing import Any

from core.templates.page_patterns import select_page_pattern


PLATFORM_TERMS = (
    "飞书",
    "企业微信",
    "企微",
    "Teams",
    "WPS",
    "钉钉",
    "Jira",
    "Office",
    "Lark",
    "WeCom",
)
MONEY_TERMS = (
    "预算",
    "投资",
    "采购",
    "成本",
    "费用",
    "年费",
    "单价",
    "总投资",
    "RMB",
    "万元",
    "元/人",
)
TIME_TERMS = (
    "1 个月",
    "3 个月",
    "6 个月",
    "30 天",
    "90 天",
    "180 天",
    "阶段",
    "里程碑",
    "时间",
    "推进",
    "实施",
    "落地",
)


def _slide_text(slide: dict[str, Any]) -> str:
    return " ".join(
        [
            str(slide.get("section_name", "")),
            str(slide.get("title", "")),
            str(slide.get("objective", "")),
            *[str(item) for item in slide.get("body_lines", [])],
        ]
    )


def _title_context(slide: dict[str, Any]) -> str:
    return " ".join(
        [
            str(slide.get("section_name", "")),
            str(slide.get("title", "")),
        ]
    )


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(term.lower() in lowered for term in terms)


def _table_lines(slide: dict[str, Any]) -> list[str]:
    return [
        str(item)
        for item in slide.get("body_lines", [])
        if "|" in str(item)
    ]


def _number_count(text: str) -> int:
    return len(re.findall(r"\d[\d,.]*", text))


def infer_semantic_primitives(slide: dict[str, Any]) -> list[str]:
    text = _slide_text(slide)
    title_context = _title_context(slide)
    table_text = " ".join(_table_lines(slide))
    semantics: set[str] = set()
    platform_count = sum(
        1 for term in PLATFORM_TERMS if term.lower() in text.lower()
    )
    number_count = _number_count(text)
    has_table = bool(_table_lines(slide))
    has_money = _contains_any(text, MONEY_TERMS)
    has_time = _contains_any(text, TIME_TERMS)

    if slide.get("slide_number") == 1 or _contains_any(
        title_context, ("封面", "cover")
    ):
        semantics.update({"title", "summary"})
        return sorted(semantics)

    is_closing = _contains_any(
        title_context,
        ("最终结论", "管理层结论", "收尾", "最终建议"),
    )
    is_decision_request = _contains_any(
        title_context,
        ("决策建议", "决策请求", "批准事项", "请批准"),
    ) or _contains_any(table_text, ("决策项", "管理意义"))
    is_risk = _contains_any(
        title_context,
        ("风险", "管控", "风险控制", "风险应对"),
    )
    is_governance = _contains_any(
        title_context,
        ("账号治理", "账户治理", "准入回收", "授权治理"),
    )
    is_coverage = _contains_any(
        title_context,
        ("人员覆盖", "账号覆盖", "覆盖口径", "人群覆盖"),
    )
    is_timeline = _contains_any(
        title_context,
        ("推进计划", "实施计划", "落地计划", "建设计划", "路线图"),
    ) or (
        _contains_any(table_text, ("时间", "关键交付"))
        and has_time
    )
    is_option_comparison = _contains_any(
        title_context,
        ("方案对比", "方案比较", "选项比较", "路径对比"),
    ) or (
        has_table
        and all(
            term in f"{title_context} {table_text}"
            for term in ("方案", "优势", "风险")
        )
    )
    is_budget_options = _contains_any(
        title_context,
        (
            "采购建议",
            "采购测算",
            "预算方案",
            "投入方案",
            "投资测算",
            "投入测算",
        ),
    ) or (
        has_money
        and _contains_any(
            table_text,
            ("购买数量", "License", "总投资", "起步方案", "扩容方案"),
        )
    )
    is_investment_strategy = _contains_any(
        title_context,
        ("投资策略", "预算策略", "服务投入", "成本策略"),
    )
    has_dual_track_structure = (
        _contains_any(text, ("Track 1", "Track 2"))
        or (
            _contains_any(text, ("双轨", "双主线", "并行主线"))
            and _contains_any(text, ("迁移", "推进", "路径", "任务"))
        )
    )
    is_dual_track = _contains_any(
        title_context,
        ("双轨", "双主线", "并行方案", "总体方案"),
    ) and has_dual_track_structure
    is_workflow = (
        _contains_any(
            title_context,
            ("协同闭环", "故障跟踪", "工单流程", "研发协同"),
        )
        or _contains_any(text, ("Jira", "工单", "研发系统"))
    ) and _contains_any(
        text,
        ("问题创建", "问题同步", "自动建群", "流程", "闭环", "同步"),
    )
    is_platform_capability = _contains_any(
        title_context,
        ("能力价值", "平台价值", "能力矩阵", "功能价值"),
    ) or (
        has_table
        and _contains_any(table_text, ("能力模块", "典型功能", "公司价值"))
    )
    is_platform_positioning = _contains_any(
        title_context,
        ("平台定位", "能力定位", "基础定位", "升级固基"),
    )
    is_trial = _contains_any(
        title_context,
        (
            "试用",
            "试点",
            "使用数据",
            "数据反馈",
            "用户反馈",
            "采用情况",
            "试运行",
        ),
    ) or (
        _contains_any(table_text, ("激活率", "试用人数", "活跃率"))
        and number_count
    )
    is_industry = _contains_any(
        title_context,
        (
            "行业",
            "市场格局",
            "竞品格局",
            "竞品观察",
            "平台格局",
            "生态格局",
            "组合趋势",
            "行业现状",
        ),
    )
    is_scenario = _contains_any(
        title_context,
        ("需求拆解", "场景分层", "需求分层", "场景矩阵"),
    ) or (
        has_table
        and _contains_any(table_text, ("协同需求", "典型对象"))
        and _contains_any(table_text, ("核心诉求", "适合平台"))
    )
    is_summary = _contains_any(
        title_context,
        ("摘要", "总览", "一页结论", "核心结论"),
    )

    if is_closing:
        semantics.update(
            {
                "executive_closing",
                "final_conclusion",
                "action_summary",
                "summary",
                "action",
            }
        )
    elif is_decision_request:
        semantics.update(
            {
                "decision_request",
                "approval_request",
                "post_approval_actions",
                "decision",
                "time",
            }
        )
    elif is_option_comparison:
        semantics.update(
            {"option_comparison", "recommendation", "decision", "comparison"}
        )
    elif is_risk:
        semantics.update(
            {
                "risk_control",
                "risk",
                "control_measure",
                "governance_loop",
            }
        )
    elif is_governance:
        semantics.update(
            {
                "account_governance",
                "admission",
                "usage_review",
                "reclaim",
                "cycle",
                "process",
            }
        )
    elif is_coverage:
        semantics.update(
            {
                "coverage_rationale",
                "headcount",
                "account_coverage",
                "metric",
                "ledger",
            }
        )
    elif is_timeline and not is_dual_track:
        semantics.update(
            {
                "implementation_timeline",
                "milestone",
                "delivery_plan",
                "time",
                "process",
            }
        )
    elif is_budget_options:
        semantics.update(
            {
                "budget_options",
                "procurement_options",
                "tiered_pricing",
                "recommendation",
                "comparison",
                "budget",
            }
        )
    elif is_investment_strategy:
        semantics.update(
            {
                "investment_strategy",
                "budget_boundary",
                "service_scope",
                "metric",
                "comparison",
                "budget",
            }
        )
    elif is_dual_track:
        semantics.update(
            {
                "dual_track_roadmap",
                "parallel_tracks",
                "migration_path",
                "system_relationship",
                "process",
            }
        )
    elif is_workflow:
        semantics.update(
            {
                "collaboration_workflow",
                "issue_flow",
                "system_relationship",
                "closed_loop",
                "external_collaboration",
                "process",
            }
        )
    elif is_platform_capability:
        semantics.update(
            {
                "platform_capabilities",
                "value_proposition",
                "capability_matrix",
            }
        )
        if has_money:
            semantics.add("investment_boundary")
    elif is_platform_positioning:
        semantics.update(
            {
                "platform_positioning",
                "operating_boundary",
                "comparison",
            }
        )
        if _contains_any(
            text,
            ("升级固基", "现状升级", "保留基础", "夯实基础"),
        ):
            semantics.update(
                {"foundation_upgrade", "dual_platform_boundary"}
            )
    elif is_trial:
        semantics.update(
            {
                "trial_metrics",
                "adoption_metrics",
                "usage_feedback",
                "data_storytelling",
                "metric",
            }
        )
        if _contains_any(text, ("激活率", "激活", "100%")):
            semantics.add("activation_rate")
    elif is_industry:
        semantics.update(
            {
                "industry_comparison",
                "market_landscape",
                "relationship_network",
                "platform_distribution",
            }
        )
        if _contains_any(text, ("使用用户提供", "证据图", "总览图")):
            semantics.add("evidence_image")
    elif is_scenario:
        semantics.update(
            {
                "scenario_segmentation",
                "needs_portfolio",
                "audience_segmentation",
                "platform_fit",
                "comparison",
            }
        )
    elif is_summary or (
        has_table
        and platform_count >= 2
        and _contains_any(table_text, ("定位", "管理策略"))
    ):
        semantics.update(
            {
                "executive_summary",
                "management_summary",
                "comparison",
                "conclusion",
            }
        )
        if _contains_any(text, ("基础连接", "轻 OA", "使用边界")):
            semantics.update(
                {"platform_positioning", "operating_boundary"}
            )
    elif has_time:
        semantics.update(
            {"implementation_timeline", "milestone", "time", "process"}
        )
    elif has_money:
        semantics.update(
            {"investment_strategy", "budget_boundary", "metric", "budget"}
        )
    elif platform_count >= 2:
        semantics.update(
            {"platform_positioning", "comparison", "platform_portfolio"}
        )

    if number_count:
        semantics.add("metric")
    if has_table:
        semantics.add("ledger")
    if platform_count >= 2:
        semantics.add("platform_portfolio")
    return sorted(semantics)


def infer_page_role(
    slide: dict[str, Any],
    semantic_primitives: list[str] | set[str],
) -> str:
    semantics = set(semantic_primitives)
    if slide.get("slide_number") == 1 or "title" in semantics:
        return "cover"
    if {"executive_closing", "final_conclusion"} & semantics:
        return "closing"
    if {"decision_request", "option_comparison"} & semantics:
        return "decision"
    if "risk_control" in semantics:
        return "risk"
    if {"budget_options", "investment_strategy"} & semantics:
        return "budget"
    if "account_governance" in semantics:
        return "process"
    if {"implementation_timeline", "dual_track_roadmap"} & semantics:
        return "roadmap"
    if {"trial_metrics", "coverage_rationale"} & semantics:
        return "dataviz"
    if {"executive_summary", "management_summary"} & semantics:
        return "summary"
    if {
        "collaboration_workflow",
        "platform_capabilities",
        "platform_positioning",
        "scenario_segmentation",
    } & semantics:
        return "architecture"
    if {"industry_comparison", "needs_portfolio"} & semantics:
        return "challenge"
    return str(slide.get("slide_role") or "challenge")


def classify_slide_semantics(
    slide: dict[str, Any],
) -> tuple[str, list[str], str | None, dict[str, Any]]:
    semantics = infer_semantic_primitives(slide)
    role = infer_page_role(slide, semantics)
    if role == "cover":
        return role, semantics, None, {
            "pattern_id": None,
            "score": 0,
            "selection_source": "cover_exempt",
            "matched_semantics": [],
        }
    pattern, selection = select_page_pattern(
        semantics,
        role,
        title_context=_title_context(slide),
    )
    return role, semantics, pattern, selection


def select_page_pattern_for_slide(
    slide: dict[str, Any],
) -> str | None:
    existing = slide.get("page_pattern")
    if existing:
        return str(existing)
    if not slide.get("section_name") and not slide.get("body_lines"):
        return None
    _, _, pattern, _ = classify_slide_semantics(slide)
    return pattern
