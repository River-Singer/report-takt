# 企业模板蒸馏 SOP

目标是将参考模板的视觉语言迁移到企业 baseline 的完整结构中，生成可以长期复用的最终 UI 设计文档。最终 HTML 是模板产品，不是分析报告、过程记录或样张合集。

## 核心原则

- 先读取 baseline 完整结构，再读取参考模板。
- 以 baseline 作为不可缩水的骨架，主题只覆盖视觉令牌和组件变体。
- baseline 同构是能力覆盖下限，不是让最终模板与 baseline 大部分相同。若结果只是换主色、字体、圆角和阴影，则判定蒸馏失败。
- 多个视觉家族必须生成多个独立最终模板，不得混合。
- 正文画布保持纯白；页眉、页脚、Logo、页码、保密级别和固定文本来自 company/chrome。
- 最终 HTML 使用英文文件名，并与内部模板名称、ID 和布局族一致。
- 最终目录不得包含中间索引 HTML、中文别名副本或过渡页面。

## Baseline 同构

最终模板必须完整继承：

- PART 1-4 和全部 `section-label`。
- 全部 H1/H2 层级和规范 section。
- 标题、文本框、网格、安全区、PPTX 对象映射和容量约束。
- 10 种 SmartArt 组件及其 HTML skeleton。
- 5 类 DataViz 示例及其图表规则。
- 企业 Slide Chrome、Company Lock、注册版式和 Codex 配图 slot。

验收时比较以下结构签名：

- `section-label`、H1、H2 的标签与 class 顺序。
- PART 标签文本和全部 H2 文本。
- `spec-section`、`slide-canvas`、SmartArt、DataViz、`data-layout`、`data-image-slot` 和代码面板数量。

主题文件的顶层模板名称和主题示例 H1 可以变化，但不得删除 baseline 节点。

## 最终命名

### Editorial Magazine Theme

- 文件名：`editorial_magazine_theme.html`
- Template ID：`editorial-magazine-theme`
- Template Name：`Editorial Magazine Theme`
- Layout Family：`EM01-EM10`

### Swiss Theme

- 文件名：`swiss_theme.html`
- Template ID：`swiss-theme`
- Template Name：`Swiss Theme`
- Layout Family：`SW01-SW22`

文件名、HTML `<title>`、页面主标题、`data-template-id`、`data-template-name` 和布局族必须一致。

## 零噪音规则

参考项目名称、仓库结构和输入别名只能用于内部分析，不得进入最终 HTML。

最终 HTML 禁止包含：

- 仓库名、源文件路径、`assets/`、`references/`。
- Style A、Style B、style-a、style-b 等输入家族别名。
- “来源于”“本模板只定义”“不混入”等来源说明。
- “上一版”“本版修正”“调试记录”“中间状态”“索引页”等过程措辞。
- “蒸馏过程”“蒸馏验收 SOP”等生产过程说明。
- HTML/CSS 中的来源、版本、调试或对比注释。

业务数据图表中的数据来源、样本范围和测算口径属于正式内容，可以保留。

## 标准流程

1. 读取 baseline，提取结构签名、组件清单和内容覆盖指标。
2. 盘点参考模板的字体、色板、网格、版式、图片规则、截图规则和校验器。
3. 逐项对比标题/文本层级、文本框/段落、栅格/安全区、PPTX 映射、排版阶层、原子组件、网格容器、容量、SmartArt、company chrome、数据可视化/表格、颜色和适用场景，形成 `template_signature_manifest`。
4. 对代表页建立组件共现图，识别整页拓扑配方：主组件、辅组件、区域比例、阅读顺序、视觉重心和重复节奏。
5. 对每个拓扑配方解释为什么这样组合、适用什么信息任务、何时禁用、容量上限和 fallback，形成 `topology_composition_grammar`。
6. 拆分视觉家族，确定最终英文文件名、Template ID 和布局族。
7. 定义主题令牌：字体、颜色角色、圆角、阴影、间距、组件变体和图表色板。
8. 运行 `scripts/build_distilled_theme_docs.py <baseline.html> <output_dir>`。
9. 对每个最终 HTML 运行零噪音扫描。
10. 运行结构同构与特色覆盖校验：
   - `validate_distilled_design_doc.py --profile editorial-magazine`
   - `validate_distilled_design_doc.py --profile swiss`
11. 运行 `validate_baseline_html.py` 检查企业 Chrome、图片 slot 和图表线型。
12. 用浏览器验证桌面和移动宽度下的溢出、拓扑配方、金字塔、图表和主题色。
13. 将最终规则回灌 prompt、reference、registry 和构建脚本。

## 模板特色覆盖门

最终主题文档必须在 baseline 对应章节中增加主题专属规则，不得只在首页放一张主题简介卡。

- 至少覆盖 10 个 `data-distilled-dimension`。
- 每个规则块必须同时写明主题决策、原因、PPTX 落地和约束。
- 瑞士主题必须提供 SW01-SW22 的 22 个拓扑配方；电子杂志主题必须提供 EM01-EM10 的 10 个拓扑配方。
- 每个拓扑配方至少包含组件组合、组合原因、适用场景、容量/fallback 中的三项。
- 任何只有版式名称、没有“为什么这样组合”的条目均视为缺失。

## 拓扑补全

- 参考模板没有直接提供某个企业拓扑时，不得留空或写“没有模板”。
- 使用 baseline 的完整 topology skeleton，再以当前主题的字体、色板、线型、圆角和布局语法覆盖。
- `sa-pyramid` 必须保留可预览 HTML/CSS 和 PPTX freeform/trapezoid 映射。
- 电子杂志主题使用衬线标题、纸面留白和编辑式层级。
- 瑞士主题使用无衬线字体、直角、发丝分隔和单一锚点色。

## 企业 HTML 原型

```html
<main class="enterprise-slide" data-slide-id="..." data-layout="E05-FIVE-CARDS">
  <header class="enterprise-header" data-lock="company_chrome">
    <div class="enterprise-eyebrow">...</div>
    <h1 class="enterprise-title">...</h1>
    <div class="enterprise-title-note">...</div>
    <div class="enterprise-title-divider"></div>
  </header>
  <section class="enterprise-content">...</section>
  <footer class="enterprise-footer" data-lock="company_chrome">...</footer>
</main>
```

图表水平参考线使用浅色 `1px dashed`。图片、截图和生成配图必须绑定 `data-image-slot`。

## Codex 配图

当安装在 Codex 且 `imagegen` 可用时：

- 先生成 `visual_asset_briefs`。
- 使用中文提示词，写清比例、用途、业务语义和主题语言。
- 禁止生成 PPT 页眉、页脚、页码、Logo、保密级别或标题框。
- 资产写入 Artifact Store，默认 `deliver_to_user=false`。
- 最终 HTML 只引用资产，不公开内部提示词，除非用户明确要求。

## 阻断条件

以下任一情况必须阻断交付：

- 结构签名与 baseline 不一致。
- baseline 的 H2、SmartArt、DataViz 或企业 Chrome 内容缺失。
- 文件名与内部模板 ID、名称或布局族不一致。
- 出现任何禁止噪音。
- 两个主题发生字体、色板、布局族或命名串线。
- 正文不再是白色画布。
- 图表水平参考线不是浅色虚线。
- 图片未绑定 slot 或包含 PPT chrome。
