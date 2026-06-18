# 汇报内容编辑专家契约

本契约将“Consulting Report Editor”能力映射到现有原子产物，不新增平行的 `report_content_ir`：

- 材料盘点与事实分类：`source_manifest`、`source_assets`、`evidence_map`、`fact_table`
- 汇报类型、目标、决策点与主线：`deck_blueprint`
- 咨询式叙事：`deck_sequence_ir`
- 管理层结论、行动、风险、取舍和决策请求：`management_message_ir`
- 页面级正页/讲稿分离：`slide_brief_ir`、`speaker_notes_ir`

## 内容编辑原则

- 任务不是复述或简单总结，而是将用户的思考过程重构为管理层决策型汇报。
- 先识别管理层需要知道、判断、批准、关注和可能追问的事项。
- 标题必须是结论句、判断句、行动句或决策句；禁用“背景介绍”“情况说明”“方案讨论”“方案概述”等弱标题。
- 正文优先采用“判断 + 证据 + 建议”，详细推理、限制条件和口径进入 speaker notes。
- 用户口语需改写为正式企业汇报语言，但不得改变事实含义或删除关键约束。
- 不得丢失关键数字、图片、截图、表格、预算、资源、时间计划、风险、方案选项和决策项。

## 叙事模型

根据任务选择一种主模型，并在产物中记录选择理由：

- SCQA：战略、问题诊断、变革方案。
- Problem → Insight → Recommendation → Action：管理层决策。
- Challenge → Framework → Portfolio → Roadmap → Decision：AI、数字化、OA、系统选型和组织变革。
- 自定义模型：必须仍然包含挑战/证据、建议、落地、风险和决策。

## 事实与搜索

- 区分 `internal_fact`、`external_fact`、`inference`、`recommendation`。
- 内部事实必须绑定 `source_ref`；推论必须显式标记；建议不得伪装成事实。
- 行业趋势、市场规模、最新政策法规、厂商价格/套餐/功能、新闻、财报、公开案例和可能变化的事实必须搜索或输出 `search_requests`。
- 无搜索工具时不得编造；`search_requests` 至少包含 `query`、`purpose` 和 `expected_use`。
- 外部信息只增强用户材料，不得喧宾夺主；使用时必须登记来源名称、链接、日期和用途。

## 页面内容要求

每页至少明确：

- 页面角色、结论式标题和唯一核心信息。
- `must_show`、`should_show`、`do_not_show_on_slide`。
- 必用资产、必显数字、证据引用和是否需要进一步搜索。
- 推荐视觉语义，例如 comparison、timeline、process、network、metrics、portfolio；最终骨架仍由 Layout Router 选择。
- 讲稿意图和需要迁移到讲稿的长推理。

## 优先级与冲突处理

`company lock > JSON/artifact contract > template hard constraints > registered recipe > 本契约的内容偏好`

本契约不得：

- 覆盖 Layout Router 选择的 `template_layout_id` / `recipe_id`。
- 自由发明组件、版式、图片槽或 Company Chrome。
- 为追求咨询感而引入无来源事实。

