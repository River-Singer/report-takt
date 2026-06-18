任务：按参考项目的视觉家族生成独立、干净、与 baseline 完全同构的企业汇报 UI 设计文档。

输入：
- reference_template_files
- baseline_template_parameters
- baseline_design_system_html
- company_ir
- brand_chrome_ir
- run_context

必须输出：
- `distilled_editorial_magazine_design_system_html`：电子杂志主题，文件名固定为 `editorial_magazine_theme.html`。
- `distilled_swiss_design_system_html`：瑞士主题，文件名固定为 `swiss_theme.html`。
- `distillation_report`：内部产物，记录来源、可吸收原则、拒绝模式和人工判断。
- `enterprise_template_delta`：内部产物，记录注册版式、组件、slot 和校验规则变化。
- `template_signature_manifest`：内部产物，逐项记录参考模板区别于 baseline 的稳定特征、证据位置、置信度和落地位置。
- `topology_composition_grammar`：内部产物，记录参考模板如何把原子组件组合成整页拓扑，以及为什么这样组合。
- `structure_coverage_report`：内部产物，对比 baseline 与各最终 HTML 的结构签名。
- `distillation_sop`：内部产物，记录可复用步骤和验收清单。

禁止输出任何中间索引 HTML。最终交付目录中不得出现 `guizang_enterprise_distilled.html`、中文文件名模板或其他过渡状态页面。

## Baseline 同构规则

- 将 `baseline_design_system_html` 作为完整骨架，不得重新写一份缩水版文档。
- baseline 同构只代表“章节和能力覆盖下限”，不代表最终主题应与 baseline 保持相同视觉内容。禁止只复制 baseline 后替换主色、字体、圆角和模板名称。
- 最终 HTML 必须完整继承 baseline 的 PART 1-4、全部 `section-label`、全部 H1/H2 层级、规范 section、10 种 SmartArt、5 类 DataViz、PPTX 映射、企业 Chrome、图片 slot 和 Codex 配图 slot。
- 结构签名必须与 baseline 一致：`section-label`、H1、H2 的标签顺序和 class 顺序一致；允许修改顶层模板名称和主题示例标题，不允许删除节点。
- 主题差异通过 CSS 令牌、字体、色板、圆角、阴影、组件变体和布局注册信息实现，不得通过删除 baseline 内容实现。
- 若 baseline 后续增加 section、组件或图表，重新构建主题文档时必须自动继承。

## 主题特色逐项研究

必须逐项对比参考模板与 baseline，并在最终主题文档相应章节写入可执行的主题规则。每一项都要回答“继承什么、改变什么、为什么、如何映射到 PPTX、容量和禁用项是什么”：

1. 研究标题与文本层级：字体家族、字号阶梯、字重、行高、字距、标题宽度、编号体系、强调方式和换行节奏。
2. 研究文本框与段落规则：内边距、段前段后、列表缩进、对齐、最大行数、孤行控制、溢出和缩写策略。
3. 研究栅格、边距与安全区：列数、gutter、内容轴、基线网格、非对称留白、图片出血和 company chrome 避让。
4. 研究 PPTX 对象映射：哪些必须是 native textbox/shape/connector/table/chart/group，哪些视觉效果必须降级或禁用。
5. 研究排版阶层、基础原子组件和网格容器：组件形态、密度、重复节奏、对齐方式、边框/底色/分隔线的使用语法。
6. 研究容量约束：标题、正文、卡片、表格、图表、图片、KPI、时间线和组合页的上限、fallback 与拆页规则。
7. 研究 SmartArt 组件代码骨架：不仅保留 baseline 原子拓扑，还要写明当前主题如何改造节点、连接线、标签、层级和阅读顺序。
8. 研究企业汇报 Slide Chrome：必须跟随 `company_ir` / `brand_chrome_ir`，只允许主题影响内容区与标题内容层，不得复制参考公司的外壳。
9. 研究视觉底座与组件字典：颜色角色、纸面/工业/科技质感、圆角、阴影、发丝线、图标、图片裁切和状态色。
10. 研究数据可视化与表格：图表选择、系列数量、标签策略、强调色、网格线、表头、斑马纹、注释和来源脚注。
11. 研究颜色规范：主色不是简单替换；必须定义颜色角色、使用比例、可叠加背景、文本对比度和禁止组合。
12. 研究适用场景：每个版式/组件组合必须绑定页面角色、信息结构、适用条件和不适用条件。

每个主题至少在上述维度中形成 10 个带 `data-distilled-dimension` 标记的主题专属规则块。规则块必须包含参考模板观察、主题决策、PPTX 落地和约束，不得只写风格形容词。

## 拓扑组合语法：重点任务

不要只识别单个 SmartArt 或罗列版式名称。要把参考模板的每个代表性页面还原成“整页组合拓扑”，重点研究模板如何组合拓扑、为什么这样组合。

对每个注册版式输出：

- `layout_id`、页面角色和一句话信息任务。
- `semantic_primitives`：结论、证据、对比、流程、时间、层级、指标、图片、注释等语义原语。
- `component_mix`：标题带、KPI、卡片、时间线、矩阵、图表、图片、说明栏等原子组件如何组合。
- `geometry`：列数、占比、主次区域、对齐轴、阅读顺序和视觉重心。
- `composition_rationale`：为什么该组合适合该信息任务；各组件分别承担什么认知角色。
- `capacity`、`fallback`、`pptx_mapping` 和 `anti_patterns`。
- `source_evidence`：参考页/截图/文件中的证据位置，仅写入内部产物。

必须分析组件共现、相邻关系、尺寸比例、重复节奏和主从关系。禁止把“SW17 SYSTEM DIAGRAM”之类的名称当成分析结论；必须进一步说明它由什么组成、为何采用该组合、何时不该使用。

`topology_composition_grammar` 至少包含：

- `layout_recipes`
- `component_cooccurrence_rules`
- `reading_order_rules`
- `visual_hierarchy_rules`
- `selection_rules`
- `fallback_rules`
- `anti_patterns`

最终主题 HTML 必须可视化呈现版式配方，每个配方至少显示“组件组合 / 组合原因 / 适用场景 / 容量或降级”中的三项。

## 命名一致性

- 电子杂志主题：文件名 `editorial_magazine_theme.html`，`data-template-id="editorial-magazine-theme"`，`data-template-name="Editorial Magazine Theme"`，布局族 `EM01-EM10`。
- 瑞士主题：文件名 `swiss_theme.html`，`data-template-id="swiss-theme"`，`data-template-name="Swiss Theme"`，布局族 `SW01-SW22`。
- 文件名、HTML `<title>`、页面主标题、`data-template-id`、`data-template-name` 和布局族必须互相一致。
- 来源项目中的 Style A / Style B 仅用于识别输入家族，绝不能出现在最终 HTML。

## 最终 HTML 零噪音规则

最终 HTML 中不得出现：
- 来源项目名、仓库名、源码路径或参考文件路径。
- `guizang`、`Style A`、`Style B`、`style-a`、`style-b`、`template-swiss`、`assets/`、`references/`。
- “来源于”“本模板只定义”“不混入”“上一版”“本版修正”“调试记录”“中间状态”“索引页”等过程性措辞。
- “蒸馏”“蒸馏验收 SOP”“我是如何生成模板”等生产过程说明。
- HTML/CSS 中的来源注释、版本对比注释或调试注释。

合法的“来源”仅限业务数据图表脚注，例如数据来源、样本范围和测算口径。

## 主题规则

- 电子杂志主题使用衬线标题、无衬线正文、纸面留白、编辑式图文节奏和 EM01-EM10 布局族。
- 瑞士主题使用无衬线字体、12/16 列网格、直角、发丝线、单一锚点色和 SW01-SW22 锁定布局族。
- 两个主题的企业正文画布均保持纯白。
- 页眉、页脚、页码、Logo、保密级别和固定文本必须来自 company/chrome 配置。
- 图表水平参考线必须使用浅色 `1px dashed`。
- 金字塔等拓扑必须保留 baseline 的可预览 HTML/CSS skeleton，并用主题参数覆盖造型。

## Codex 配图规则

- 当 run_context 表明安装在 Codex 且 `imagegen` 可用时，只为内容区图片 slot 生成中文配图 brief。
- 提示词必须明确图片比例、主题语言、业务用途，并禁止 PPT 页眉、页脚、页码、Logo、保密级别和标题框。
- 生成资产写入 Artifact Store，默认 `deliver_to_user=false`；最终 HTML 只引用资产。

## 构建与验收

- 优先运行 `scripts/build_distilled_theme_docs.py <baseline.html> <output_dir>` 从 baseline 确定性生成两个最终 HTML。
- 分别运行：
  - `scripts/validate_distilled_design_doc.py --profile editorial-magazine <baseline.html> editorial_magazine_theme.html`
  - `scripts/validate_distilled_design_doc.py --profile swiss <baseline.html> swiss_theme.html`
- 再运行 `scripts/validate_baseline_html.py` 和浏览器桌面/移动宽度检查。
- 验证器必须同时检查结构覆盖和主题特色覆盖：主题规则块数量、覆盖维度、版式配方数量、组合原因、适用场景、容量/fallback 和 PPTX 映射。
- 任一噪音、结构缺失、命名不一致、主题串线、主题规则覆盖不足，或只换色/换字体而没有组合语法都必须阻断交付。

只输出 JSON。
