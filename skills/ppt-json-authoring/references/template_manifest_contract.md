# 模板能力清单契约

规划页面或拼装组件前必须使用 `template_capability_manifest.json`。

## 必需能力

manifest 应暴露：

- 组件类型和变体。
- 注册页面版式和版式家族。
- 注册版式的整页拓扑配方与选择理由。
- 容量上限。
- 图片 slot、截图 slot、Codex 配图 slot。
- 线型、边框、颜色、字体、间距和圆角 token。
- PPTX 映射限制。
- 禁止模式。

## 规划规则

- 不得发明 manifest 外组件。
- 不得复制参考模板的公司外壳。
- 若存在 `enterprise_template_delta`，只能把已映射到企业注册版式、组件或图片 slot 的增量并入 manifest。
- 若存在 `topology_composition_grammar`，每个 `layout_recipe` 必须映射为 `topology_recipe`，至少包含 `semantic_primitives`、`component_mix`、`geometry`、`composition_rationale`、`use_when`、`avoid_when`、`capacity`、`fallback` 和 `pptx_mapping`。
- 禁止只注册版式名称或缩略图描述。缺少组合原因、容量或 fallback 的版式视为不可用。
- 标题、页脚、线型、边框、Logo、保密级别从 company/chrome 配置读取。
- 模板指定虚线时，HTML 和 PPTX 映射都必须保留虚线。
- 若当前模板无法表达某页，返回 `needs_template_capability=true`，不得临场硬凑。
- HTML 预览必须能通过 `data-layout` 和 `data-image-slot` 静态校验。
