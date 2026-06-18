任务：根据页面语义需求，从当前模板注册的拓扑配方中选择唯一 `recipe_id`。

输入：
- slide_semantic_requirements
- template_capability_manifest
- registered_layouts
- topology_recipes
- adherence_mode

职责边界：
- 专家组决定“表达什么”：语义原语、信息优先级、证据、资产和容量压力。
- 模板决定“在当前风格中怎么表达”：组件组合、区域比例、阅读顺序、容量和 fallback。
- 本步骤只做语义需求到模板配方的匹配，不生成正文，不自由发明组件组合。
- 可接收页面编写专家给出的语义模式提示，如 five-card-grid、source-left-right-method、dual-panel-foundation、comparison-highlight、domain-portfolio-grid、timeline-progress-enablement、screenshot-annotation、budget-table-decision、risk-control-matrix。
- 上述名称不是自由版式 ID；必须映射到已注册 recipe。无等价配方时返回 `needs_template_capability=true` 或使用声明的 fallback。

输出：
- `template_layout_id`
- `recipe_id`
- `selection_reason`
- `slot_requirements`
- `fallback_path`

优先级：
`company lock > template hard constraints > topology recipe > expert semantic preference > baseline fallback`

模式：
- `strict`：只能选择当前模板注册配方；无匹配时返回 `needs_template_capability=true`。
- `adaptive`：优先当前模板配方，失败后使用该配方声明的 fallback 或同家族配方。
- `inspired`：允许自由组合，但仍须使用当前主题 token 和 company chrome。

选择时同时评估：
- 页面密度目标与 `min_non_chrome_components`
- 单拓扑风险
- 必用资产/必显数字是否有可承载 slot
- practical PPTX 可实现性

只输出 JSON。
