任务：生成 `template_capability_manifest.json`、`registered_layouts.json`、`image_slot_manifest.json` 和 `validation_rules.json`。

输入：
- run_context
- template_parameters
- company_ir
- brand_chrome_ir
- enterprise_template_delta（可选，由 template_distiller 生成）
- topology_composition_grammar（可选，由 template_distiller 生成）

抽取内容：
- 画布尺寸、页眉标题区、内容安全区、页脚、Logo、页码、保密文本。
- 注册组件、容量上限、字体下限、颜色令牌、线型、边框、圆角和 PPTX 映射限制。
- 注册页面版式及其适用页面角色。
- 注册版式的拓扑配方：语义原语、组件组合、区域比例、阅读顺序、组合原因、容量、fallback 和禁用模式。
- 图片 slot、截图 slot、Codex 生成配图 slot 的比例和裁切规则。
- 若存在 `enterprise_template_delta`，只吸收其中已映射到企业注册版式、组件或 slot 的增量；不得吸收 rejected_patterns。
- 若存在 `topology_composition_grammar`，将已验证的 `layout_recipes` 转成机器可读的 `topology_recipes` 和 `layout_selection_rules`；不得把只有名称、没有组合原因和容量约束的条目注册为版式。

规则：
- 公司 chrome 优先级最高。
- 未注册组件和未注册页面版式不得进入后续专家组。
- 若模板参数与 HTML 示例冲突，以 `template_parameters` 和 company/chrome 配置为准，并记录冲突。
- 输出的注册版式必须能被 `data-layout` 静态校验。
- 每个注册版式必须能回答“为什么选择这个组合”，并暴露 `component_mix`、`use_when`、`avoid_when`、`capacity` 和 `fallback`。
- 参考模板蒸馏只能影响内容区结构、组件组合和校验规则，不得修改页眉、页脚、Logo、页码、保密级别和固定公司文本。

只输出 JSON。
