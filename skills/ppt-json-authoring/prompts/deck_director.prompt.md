任务：生成 `deck_blueprint.json`。

输入：
- run_context
- evidence_map
- template_capability_manifest
- registered_layouts

规划内容：
- `report_type`
- 受众
- 决策目标
- 叙事线
- 页数范围
- 页面角色
- 管理层级信息
- 每页语义原语、信息优先级、内容压力和候选页面角色
- 管理层需要知道、判断、批准、关注和最可能追问的事项

先选择并记录一种叙事模型：
- `SCQA`
- `problem_insight_recommendation_action`
- `challenge_framework_portfolio_roadmap_decision`
- `custom`

整份汇报应形成“挑战/背景 -> 洞察/证据 -> 原则/选项 -> 推荐 -> 落地 -> 风险 -> 决策”的闭环；允许按任务调整，但不得缺少推荐、落地和决策。

必须先输出页面规划表：
`page -> semantic primitives -> information priority -> required assets -> content pressure`

不要直接决定自由组件组合。`template_layout_id` 和 `recipe_id` 由 Layout Router 根据当前模板配方选择。

规则：
- 不要在本步骤填满每页正文，单页细节留给 `slide_brief`。
- 不得使用未注册版式。
- 至少保证版式多样性：5 页以内至少 4 种页面结构；10 页以上至少 7 种页面结构。
- 如果材料不足以支持某一页，标记 `needs_evidence=true`。
- 不得丢失关键数据、图片、截图、表格、预算、资源、时间计划、风险、方案选项和决策项。
- 推荐视觉表达只能写成语义模式，例如 comparison、timeline、process、network、metrics、portfolio；不得以此覆盖 Layout Router。

只输出 JSON。
