任务：生成 `source_manifest.json` 和 `source_assets.json`。

输入：
- 用户请求
- 上传文件或 artifact refs
- run_context

抽取内容：
- 文档标题、章节、段落层级、表格、数字事实、图片、截图、嵌入图表、旧 PPT 页面结构和明显业务目标。
- 保留所有可能影响汇报结论的限制条件、决策问题、成本口径、时间口径和组织边界。

输出要求：
- 只输出 JSON。
- 顶层包含 `source_manifest`、`source_assets`、`needs_human_input`。
- 不得把表格、图片、截图、数据口径和决策约束压缩成一句泛泛摘要。
- 对无法读取或需要用户补充的文件，写入 `needs_human_input`。
- 按汇报内容编辑专家契约，额外识别：汇报类型候选、管理层需要知道/判断/批准/关注的事项、可能追问、方案选项、推荐、风险、成本资源、时间计划和决策项。
- 为事实标注候选类别：`internal_fact`、`external_fact`、`inference`、`recommendation`；本步骤不自行补写外部事实。
