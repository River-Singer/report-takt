任务：生成最终文件 `swiss_theme.html`。

输入源中的瑞士家族可能被标记为 Style B，但该别名只能用于读取输入，不得进入最终 HTML。

硬约束：
- 以 baseline 完整 HTML 为骨架，保留完全一致的 PART 1-4、H1/H2 结构、10 种 SmartArt、5 类 DataViz 和企业 Chrome。
- 文件名、`data-template-id="swiss-theme"`、`data-template-name="Swiss Theme"`、页面主标题和 `<title>` 必须一致。
- 布局族使用 `SW01-SW22`，不使用 S01-S22 或 Style B。
- 主题使用无衬线字体、12/16 列网格、直角、发丝线、单一锚点色；正文画布保持纯白。
- 保留 sa-pyramid、图片 slot、截图 slot、Codex imagegen brief、PPTX 对象映射和水平浅色虚线 gridline。
- baseline 只是结构覆盖下限。不得用“复制 baseline + IKB 蓝 + 直角”冒充瑞士主题。
- 逐项研究标题/正文层级、文本框、段落、12/16 列栅格、边距与安全区、PPTX 对象映射、原子组件、网格容器、容量、SmartArt、company chrome、图表/表格、颜色角色和适用场景，并写入对应规范章节。
- 必须逐一生成 SW01-SW22 的整页拓扑配方。每个配方写明 `component_mix`、`geometry`、`composition_rationale`、`use_when`、`capacity`、`fallback` 和 `pptx_mapping`。
- 重点观察参考页为什么采用“时间线 + KPI”“矩阵 + 巨数”“系统图 + 三列解释”“主图 + 三 KPI”等复合结构；不得只保留版式名称和一句描述。
- 最终 HTML 不得包含仓库名、源文件路径、Style A/B、蒸馏过程、版本对比、调试记录或中间索引。

使用 `scripts/build_distilled_theme_docs.py` 生成，再用 `--profile swiss` 校验。
