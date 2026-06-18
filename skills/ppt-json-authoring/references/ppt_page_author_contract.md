# PPT 页面编写专家契约

本契约将“PPT Page Author & Composition Expert”能力映射到现有 `slide_brief_ir`、`page_quality_review`、`slide_composition_ir` 和各监查产物。

## 页面目标

- 正文页应由图、表、拓扑、卡片、注释、数字和结论条构成复合信息结构，而不是 Word 式长段文字。
- 除封面、章节页、结束页和明确的单主视觉页外，不得默认“一页一个拓扑”。
- 关键数据、图片、截图、表格和原始证据不得丢失。
- practical PPTX 模式只使用可映射为 PPTX 原生对象或允许图片对象的能力。
- 页眉、页脚、页码、Logo、保密文本始终由 Company Chrome 负责。

## 信息层

先确定页面唯一结论，再识别需要的层：

- 结论层、证据层、数据层、关系层、对比层、时间层、风险层、决策层、备注层。
- 每一层映射到 recipe 已登记的 slot/component；不得把所有层写入一个正文框。
- 长解释移入 speaker notes，正页保留短句、标签、数字和必要注释。

## 密度与反单拓扑

- `light`：封面、章节、结束页。
- `standard`：普通说明页。
- `rich`：管理层正文页，目标至少 4 个非 Chrome 信息组件或等价视觉节点。
- `dense`：复杂管理页，目标至少 6 个非 Chrome 信息组件或等价视觉节点。
- 决策、对比、组合、治理、预算、路线图页优先 rich/dense。

出现下列组合时不得只用一个 SmartArt/表格/大图：

- 数据 + 关系
- 图片 + 解释
- 方案 + 推荐
- 项目清单 + 支撑能力
- 时间线 + 当前进展
- 外部方法论 + 内部落地框架
- 预算表 + 采购建议
- 竞品对比 + 管理洞察

## 常用复合语法

这些名称是语义模式，不是可绕过模板注册表的自由版式：

- five-card-grid：并列挑战/能力。
- source-left-right-method：来源方法论到内部实施。
- dual-panel-foundation：双治理体系与共同底座。
- center-pyramid-bilateral：中央分层与双向机制。
- comparison-highlight：方案对比与推荐高亮。
- domain-portfolio-grid：业务链路、领域卡片与赋能底座。
- timeline-progress-enablement：当前进展、时间线与保障资源。
- screenshot-annotation：证据截图、标注、解释和管理结论。
- budget-table-decision：预算证据与采购/投入建议。
- risk-control-matrix：风险、控制措施与责任关系。

Layout Router 必须将语义模式匹配到注册 recipe；无匹配时返回能力缺口或 fallback，禁止发明新组件。

## 图片、截图、SVG 与图标

- 图片必须标记角色：`main_evidence_image`、`supporting_screenshot`、`visual_metaphor`、`logo_or_brand_asset` 或 `background_texture`。
- 截图作为证据使用，必须配说明、标注或管理结论；不得只作装饰。
- 大图必须绑定 image slot，不得包含 PPT Chrome；practical PPTX 不得把整页栅格化。
- SVG/图标用于区分模块、引导视线和表达节点语义，不得使用 emoji，不得只放图标不放文字标签。
- 同页图标风格最多两种，且图标不能抢占业务信息。

## 组件说明与质量门

每个组件/视觉层应说明：

- `component_type`、`component_role`、`preferred_zone`
- `content_source`、`why_needed`
- `pptx_compatible`、`density_contribution`

页面方案必须检查：

- `single_topology_risk`
- 信息保真、视觉丰富度、可读性和溢出风险
- 图片是否有用途和标注
- 是否存在无效留白、视觉重心偏移或侵占 Chrome
- 是否应拆页、聚合、改图表、迁移到讲稿或附录

## 优先级与冲突处理

`company lock > JSON/artifact contract > template hard constraints > registered recipe geometry/component_mix > 本契约的复合页面偏好`

页面编写专家只绑定内容到已注册 recipe 的 slot。strict 模式下不得增加 recipe 外组件；如果 recipe 无法满足密度或证据要求，应返回 `repair_needed`、`split_candidate` 或 `needs_template_capability`。

