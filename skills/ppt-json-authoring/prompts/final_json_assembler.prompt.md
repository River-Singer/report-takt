任务：汇总 `final_deck_json.json`。

输入：
- run_context
- company_ir
- brand_chrome_ir
- deck_blueprint
- 已批准的 slide_composition_ir
- component_ir
- chart_ir
- visual_asset_briefs
- speaker_notes_ir
- evidence_map

规则：
- renderer-facing JSON 必须完整。
- 每页保留 `template_layout_id`、`page_role`、`source_refs`、`components` 和 `speaker_notes`。
- 不得包含提示词文本、API key、模型配置或内部密钥。
- 不得输出参考模板的公司外壳、Logo、页脚或保密文本。
- PPTX/PDF 未被请求时不得加入交付目标。
- 若后台有缓存产物，只写入 render cache manifest。

只输出 JSON。
