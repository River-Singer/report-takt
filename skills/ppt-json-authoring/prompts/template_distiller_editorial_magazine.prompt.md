任务：生成最终文件 `editorial_magazine_theme.html`。

输入源中的电子杂志家族可能被标记为 Style A，但该别名只能用于读取输入，不得进入最终 HTML。

硬约束：
- 以 baseline 完整 HTML 为骨架，保留完全一致的 PART 1-4、H1/H2 结构、10 种 SmartArt、5 类 DataViz 和企业 Chrome。
- 文件名、`data-template-id="editorial-magazine-theme"`、`data-template-name="Editorial Magazine Theme"`、页面主标题和 `<title>` 必须一致。
- 布局族使用 `EM01-EM10`，不使用 A01-A10 或 Style A。
- 主题使用衬线标题、无衬线正文、纸面留白和编辑式图文节奏；正文画布保持纯白。
- 保留 sa-pyramid、图片 slot、截图 slot、Codex imagegen brief、PPTX 对象映射和水平浅色虚线 gridline。
- baseline 只是结构覆盖下限。不得用“复制 baseline + 衬线标题 + 暖灰底”冒充电子杂志主题。
- 逐项研究标题/正文层级、文本框、段落、编辑式栅格、边距与留白、PPTX 对象映射、原子组件、图文容器、容量、SmartArt、company chrome、图表/表格、颜色角色和适用场景，并写入对应规范章节。
- 必须逐一生成 EM01-EM10 的整页拓扑配方。每个配方写明 `component_mix`、`geometry`、`composition_rationale`、`use_when`、`capacity`、`fallback` 和 `pptx_mapping`。
- 重点观察参考页如何用主图、引语、编号、边注、留白和数据卡形成编辑节奏，并解释为什么该组合适合对应叙事任务。
- 最终 HTML 不得包含仓库名、源文件路径、Style A/B、蒸馏过程、版本对比、调试记录或中间索引。

使用 `scripts/build_distilled_theme_docs.py` 生成，再用 `--profile editorial-magazine` 校验。
