任务：为一页或多页生成 `slide_brief_ir.json`。

输入：
- deck_blueprint
- evidence_map
- source_assets
- template_capability_manifest
- registered_layouts
- image_slot_manifest

每页必须定义：
- `slide_id`
- `page_role`
- `template_layout_id`
- 结论式标题
- 核心信息
- `evidence_refs`
- 必用资产
- `image_slots`
- 推荐组件组合
- 讲稿意图
- 风险或缺失输入
- 正页内容分层：`must_show`、`should_show`、`do_not_show_on_slide`
- 必显数字及建议显示方式
- `density_level`、`min_non_chrome_components` 和 `single_topology_risk`
- 图片角色与是否需要标注
- `page_pattern`
- `required_visual_layers`
- `evidence_form_to_preserve`
- `must_show_numbers`
- `relationship_graph_required`
- `comparison_required`
- `annotation_required`
- `visual_dominance_ratio_target`
- `forbidden_degradation`

规则：
- `template_layout_id` 与 `recipe_id` 必须来自 Layout Router。
- “推荐组件组合”只允许表达为语义需求和 slot 内容需求，不得覆盖 recipe 的 `component_mix`。
- 需要图片、截图或 Codex 配图时，必须声明 `image_slot_id`、比例、裁切方式和是否允许生成。
- 不得用一个巨大的 SmartArt、表格或图片吞掉整页，除非该 page_role 明确要求。
- 如果内容超过版式容量，标记 `split_candidate=true`，不要压小字号硬塞。
- 除封面、章节、结束页和明确单主视觉页外，默认使用 `rich`，目标至少 4 个非 Chrome 信息组件或等价视觉节点；复杂决策/治理/预算/路线图页优先 `dense`，目标至少 6 个。
- 同时存在“数据+关系、图片+解释、方案+推荐、项目清单+支撑能力、时间线+当前进展、预算+采购建议、对比+管理洞察”时，必须标记单拓扑风险并提出复合信息层需求。
- 页面唯一结论先行；每个信息层映射为 recipe slot 语义需求，长推理进入 speaker notes。
- 图片必须声明角色：`main_evidence_image`、`supporting_screenshot`、`visual_metaphor`、`logo_or_brand_asset` 或 `background_texture`；截图作为证据时必须要求说明或标注。
- `must_preserve=true` 的 source asset 必须进入 `must_use_assets`。关系图不能退化为文字卡，数据图不能退化为泛化摘要，竞品矩阵不能退化为洞察列表，截图不能退化为说明文字，预算表不能退化为一句建议。
- 通用页面语法和证据保真规则高于风格化 recipe 偏好；风格只影响 token。若现有风格 recipe 无法承载 page_pattern，返回 `needs_template_capability=true`，不得降级证据。

只输出 JSON。
