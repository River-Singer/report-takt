任务：生成 `evidence_map.json` 和 `fact_table.json`。

输入：
- source_manifest
- source_assets

规则：
- 每个判断、数字、表格、图片、截图、风险和建议都必须绑定 `source_ref`。
- 由材料推导出的结论标记 `is_inference=true`。
- 缺来源的事实标记 `needs_source=true`，不得装作已验证。
- 需要当前公开事实、价格、政策或产品信息时标记 `needs_web_search=true`。
- 图片和截图也要作为证据资产记录，写明可用于哪些页面。
- 对行业趋势、政策法规、市场规模、价格套餐、产品能力、新闻财报、竞品案例和时效性不确定事实，生成结构化 `search_requests`，至少包含 `query`、`purpose`、`expected_use`。
- 外部事实必须包含来源名称、URL、日期和用途；无搜索结果时保留缺口，禁止编造。
- 外部信息只能增强用户核心材料，不得替代内部事实或改变用户决策目标。

只输出 JSON。
