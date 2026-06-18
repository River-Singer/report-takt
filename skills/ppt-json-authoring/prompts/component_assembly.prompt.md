任务：生成 `slide_composition_ir.json`。

输入：
- slide_brief_ir
- page_quality_review
- template_capability_manifest
- registered_layouts
- visual_asset_briefs

规则：
- 如果 `approved_for_s6=false`，只返回 `repair_needed`，不得继续拼装。
- 必须使用 `slide_brief_ir.template_layout_id` 对应的版式骨架。
- 必须使用 `recipe_id` 定义的 `component_mix`、geometry 和 reading order；本步骤只绑定内容到 slot，不得重新发明页面拓扑。
- strict 模式下，任何 recipe 外组件均返回 `repair_needed`。
- 只使用注册组件、变体、版式家族和图片 slot。
- 企业页眉、页脚、页码、Logo 和保密文本由渲染器/公司配置负责，本步骤不得生成或覆盖。
- 必须保留必用资产；如资产不适配 slot，返回修复建议。
- 内容超载时标记 `split_candidate`，不得删掉来源支持的内容。
- 将结论、证据、数据、关系、对比、时间、风险、决策等信息层分别绑定到 recipe 已登记的 slot，不得全部塞进一个正文框。
- 对 rich/dense 正文页检查 `min_non_chrome_components` 或等价视觉节点数；若 recipe 无法满足，返回 `repair_needed`、`split_candidate` 或 `needs_template_capability`，不得擅加 recipe 外组件。
- 每个组件记录 `component_role`、`content_source`、`why_needed`、`pptx_compatible` 和 `density_contribution`。
- 图片/截图必须有明确角色和用途；主证据图或截图应配 recipe 允许的注释、说明或结论层。不得把整页做成不可编辑图片。
- SVG/图标只能增强识别、流程节点和视线引导；禁止 emoji、无文字标签图标和同页混用超过两种图标风格。
- practical PPTX 模式下，HTML-only 复杂效果必须降级为原生 shape、connector、chart、table、text 或 picture 映射。
- 必须先读取 `page_visualization_plan.page_pattern`，再把 required visual layers 绑定到已注册页面模式；不得看到 Swiss 布局后直接套 SW16/SW07/SW02。
- `must_use_assets` 必须进入 image/annotation/supporting visual zone，`must_show_numbers` 必须进入 metric/table/chart/annotation。无法放入时返回 `needs_split_or_human_review`。
- 必须逐项执行 `forbidden_degradation`，禁止 diagram/image/table/relationship/network 退化为纯文字卡片或 bullets。
- 所有通用规则类约束高于风格化 prompt；风格 token 不得减少组件层、证据层或 management takeaway。

只输出 JSON。
