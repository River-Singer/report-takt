# final_deck_json 契约

`final_deck_json` 是确定性渲染器唯一可信输入。

## 必需顶层字段

- `schema_version`
- `deck_id`
- `title`
- `company`
- `output_profile`
- `slides`
- `evidence_refs`

## 页面要求

每页必须包含：

- `slide_id`
- `page_role`
- `template_layout_id`
- `title`
- `message`
- `components`
- `speaker_notes`
- `source_refs`

组件必须使用模板注册的 `component_type`、`variant`、`layout_family` 和 slot。不要在 final JSON 中写最终像素坐标；坐标属于 `layout_ir`。

## 禁止内容

- 提示词文本。
- API key 或模型配置密钥。
- 参考模板的公司外壳、Logo、页脚、版权或保密文本。
- 要求渲染器用 AI 编造缺失内容的指令。
- 未绑定 evidence ref 的关键事实。
