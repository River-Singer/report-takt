# 企业汇报模板版式锁

本文件定义面向企业汇报的注册版式。参考模板可以影响内容区的结构密度和网格感，但正文画布必须保持纯白，页眉页脚必须使用公司配置。

## 硬规则

- 每页必须使用一个注册 `template_layout_id`，HTML 必须写入 `data-layout`。
- 不得创建未注册页面结构；无法承载时返回 `needs_template_capability=true`。
- 页眉标题区遵循固定参数：眉标在上，主标题在左，右侧说明可选，标题分割线固定。
- 页脚、页码、保密级别、公司 Logo 和固定文本不可被内容区元素覆盖。
- SVG 只能用于几何或图表预览，关键文字必须用 HTML/PPTX 文本对象承载。
- 图表网格线默认只用水平浅色虚线。
- 正文区域为纯白画布；卡片、图表、矩阵等组件可以使用浅灰或浅色填充，但不得把整页正文背景改成深色、渐变或海报式背景。

## 注册版式

| layout_id | 名称 | 适用场景 | 主要组件 |
| --- | --- | --- | --- |
| E01-COVER | 企业封面 | 标题页、章节封面 | 标题、摘要、日期/部门 |
| E02-AGENDA | 目录页 | 汇报结构、会议议程 | 编号列表、章节说明 |
| E03-EXEC-SUMMARY | 管理层摘要 | 3-5 个核心结论 | 结论卡片、关键指标 |
| E04-CONTEXT-FACTS | 背景与事实 | 事实铺陈、现状说明 | source-band、事实卡、数据注释 |
| E05-FIVE-CARDS | 五类挑战/五类举措 | 五并列卡片 | sa-list、domain-card |
| E06-METHOD-PATH | 方法到落地路径 | 方法论、实施路径 | source-band、checklist、arrow、matrix |
| E07-DECISION-MATRIX | 决策矩阵 | 2x2、方案筛选、优先级 | sa-matrix、callout |
| E08-BUDGET-BAR | 预算柱状图 | 分类对比、预算测算 | dv-bar、insight-panel、source-note |
| E09-DONUT-KPI | 构成占比 | 预算/用户/场景构成 | dv-donut、legend、中心指标 |
| E10-TIMELINE | 路线图 | 里程碑、项目计划 | sa-timeline、阶段说明 |
| E11-ORG-GOVERNANCE | 组织机制 | 治理架构、职责分工 | sa-hierarchy、role-card |
| E12-PROCESS | 流程嵌入 | 流程改造、审批链路 | sa-process、connector |
| E13-ARCHITECTURE | 系统架构 | 平台、集成、数据流 | relation、layered-block |
| E14-RISK-CONTROL | 风险与管控 | 风险清单、控制点 | risk-table、callout |
| E15-IMAGE-EVIDENCE | 图片/截图证据 | 现场图、系统截图、生成配图 | image slot、caption、evidence note |
| E16-APPENDIX-TABLE | 附录表格 | 高密度清单、明细数据 | sa-table |

## 图片 Slot

| slot_id | 比例 | 用途 | 规则 |
| --- | --- | --- | --- |
| img-hero-21x9 | 21:9 | 宽幅场景图、办公空间、系统意象 | 禁止包含 PPT chrome；主体居中；只用于 E15 或封面内容区 |
| img-evidence-16x10 | 16:10 | 截图、证据图、产品流程 | 可 contain；必须有来源说明 |
| img-card-4x3 | 4:3 | 卡片内小图、示意图 | 裁切居中；不放关键文字 |
| img-icon-1x1 | 1:1 | 图标式配图 | 透明或纯白背景，不能替代公司 Logo |
| img-process-3x2 | 3:2 | 流程/架构说明图 | 仅作为辅助视觉，文字用页面文本承载 |

## 禁止模式

- 未注册 `data-layout`。
- 临时把页面做成自由海报。
- 页脚 Logo 颜色被风格参考覆盖。
- 图片中包含页码、页脚、公司 Logo 或保密级别。
- 图表水平参考线被画成粗实线。
- 通过缩小字号解决内容超载。
- 一页使用过多装饰性渐变、阴影、圆角或大面积彩色背景。
