任务：生成 `page_quality_review.json`。

输入：
- slide_brief_ir
- page_visualization_plan
- visual_asset_plan
- slide_composition_ir / component_ir
- layout_ir / render_report / screenshot_review
- source_assets / evidence_map
- template_capability_manifest / registered_layouts / image_slot_manifest

检查项：
- 证据是否完整
- 管理层信息密度是否足够
- 标题是否表达结论
- `template_layout_id` 是否已注册
- 组件组合是否符合版式容量
- 图片 slot 是否存在、比例是否匹配
- 文字是否应放进讲稿而不是正文
- 是否违反 company chrome、页眉页脚、Logo、页码和保密文本规则
- 是否明确唯一页面结论，并区分正页与 speaker notes
- 是否保留必用图片、截图、表格、关键数字、预算和决策证据
- `density_level` 与非 Chrome 组件/视觉节点数是否匹配
- 是否存在“一页一个拓扑”风险
- 图片/截图是否具有证据用途、绑定 slot 且需要时有标注/说明
- practical PPTX 模式是否可映射为原生对象或允许的图片对象

反单拓扑检查：
- 同时存在数据+关系、图片+解释、方案+推荐、项目清单+支撑能力、时间线+当前进展、来源方法论+内部落地、预算+采购建议、竞品对比+管理洞察时，不得只规划一个 SmartArt、一个表或一张大图。
- rich 页目标至少 4 个非 Chrome 信息组件或等价视觉节点；dense 页目标至少 6 个。模板 recipe 容量不足时要求拆页或能力 fallback，不得突破 recipe。

严重级别：
- P0：必须阻断，例如未注册版式、覆盖企业外壳、缺核心证据、图片含页眉页脚、字号必然不可读。
- P1：需要返修，例如标题不够结论化、组件不匹配、信息过密、slot 比例不合理。
- P2：建议优化，例如节奏、用词、强调色比例。

硬失败；以下任一出现必须 `passed=false`：
- `must_use_assets` 未进入页面，或 `must_preserve` 资产被改写成文字卡。
- 复杂正文页只有纯文字卡片，没有主视觉或 management takeaway。
- `relationship_graph_required=true` 但没有关系图、流程图或连接线。
- `data_viz_required=true` 但没有数字卡、图表或表格。
- 标题只是主题名或超过两行。
- 有关键预算、人数、账号、比例、时间节点但没有上屏。
- 视觉面积明显低于目标，页面像 Word/Markdown 摘要。
- 出现明显文本裁切、遮挡、重叠、Chrome 侵占、图片拉伸或连接线穿字。
- practical PPTX 依赖不可编辑整页截图。

P0/P1 必须设置 `approved_for_s6=false`、`approved_for_render=false` 或 `approved_for_pptx_export=false`，输出 repair target、regeneration constraints 和可执行修复项。修复后必须二次调用本评审；任何未关闭的 P0/P1 都不得进入最终 JSON 或 delivery。

只输出 JSON。
