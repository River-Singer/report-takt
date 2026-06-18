<div align="center">

# Report Takt

### 面向企业报告的 AI 演示文稿生成流水线

将 Markdown、纯文本或 Word 文档转换为结构化、可验证的 HTML 演示文稿，并按需导出可编辑 PPTX 与 PDF。

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-PPTX%20编译-339933?logo=nodedotjs&logoColor=white)
![Tests](https://img.shields.io/badge/tests-54%20passed-2EA44F)
![Status](https://img.shields.io/badge/status-local%20pipeline%20ready-2563EB)

</div>

---

## 项目简介

Report Takt 是一套 **HTML-first 的企业级 PPT 生成框架**。项目不直接拼接幻灯片，而是先将业务文档转化为多层结构化中间表示（IR），再完成证据绑定、叙事规划、模板匹配、版式求解、渲染、质量校验与自动修复。

这种设计让内容生产过程可追踪、可验证、可修复，也便于定位内容覆盖、版式、品牌规范和交付文件中的问题。

```text
业务文档
  └─> 内容解析与证据提取
       └─> 证据映射与来源覆盖
            └─> 页面意图、标题与视觉规划
                 └─> 模板配方、组件拼装与版式求解
                      └─> 质量门禁与自动修复
                           └─> HTML / 可编辑 PPTX / PDF
```

## 核心能力

- **多格式输入**：支持 `.md`、`.markdown`、`.txt` 和 `.docx`
- **多目标交付**：默认生成 HTML，可按需导出 PPTX、PDF
- **可编辑 PPTX**：优先使用原生文本框、形状和连接线，而非整页图片
- **模板化生成**：内置基础模板与 Swiss Theme，支持严格、适配、灵感三种遵循模式
- **结构化叙事规划**：从整份 Deck Blueprint 到逐页 Slide Brief，保留受众、结论、证据与页面角色
- **来源覆盖校验**：关键事实、数字、图表和图片均可回溯到输入材料
- **企业页面模式库**：覆盖管理摘要、选项比较、时间线、架构图、KPI、风险与实施路线等常见 B2B 页面
- **企业品牌约束**：通过 Company IR 与 Brand Chrome IR 固化品牌和页面框架
- **图片生成路由**：支持 Codex 图片任务清单及 AiHubMix 自动生图
- **全链路可追踪**：保留内容、组件、页面意图、布局和验证报告等中间产物
- **自动质量门禁**：检查 JSON 契约、来源覆盖、版式边界、品牌规范、文本拥挤及 PPTX 结构
- **自动修复回路**：根据结构化问题生成修复计划，重新布局并执行二次质量复核

## 整体 SOP

Report Takt 的 SOP 分为“内容理解与规划”“页面生产”“质量修复与交付”三个阶段。Prompt 注册表定义完整专家角色；当前本地流水线为了保证可重复执行，会把部分角色落实为确定性规则、验证器或预构建模板包，而不是每次都进行一次独立模型调用。

```mermaid
flowchart LR
    A["输入材料"] --> B["运行上下文与材料盘点"]
    B --> C["证据映射与视觉资产侦察"]
    C --> D["模板选择、蒸馏与能力分析"]
    D --> E["整份汇报规划与来源覆盖校验"]
    E --> F["标题、逐页 Brief 与视觉计划"]
    F --> G["资产处理、组件拼装与版式求解"]
    G --> H["预渲染质量门"]
    H --> I["HTML / PPTX / PDF 渲染"]
    I --> J["渲染后质量门"]
    J -->|不通过| K["修复计划与布局修复"]
    K --> J
    J -->|通过| L["交付质量基准与产物归档"]
```

### SOP 节点总览

| 节点 | 核心动作 | 主要输入 | 主要输出 | 参与的 Prompt 文件 |
| --- | --- | --- | --- | --- |
| 1. 建立运行上下文 | 固化交付目标、模板、品牌、图片模式和全局硬约束 | CLI 参数、配置文件 | `run_context.json`、运行契约 | `global_charter.prompt.md` |
| 2. 盘点材料 | 读取 MD/TXT/DOCX，识别段落、表格、图片和附件 | 原始业务文档 | `content_ir.json`、`source_manifest.json`、资产清单 | `material_inventory.prompt.md`、`asset_extraction.prompt.md` |
| 3. 建立证据映射 | 将事实、数字、观点和资产绑定到来源 | Content IR、来源清单 | `evidence_map.json`、事实表 | `evidence_mapping.prompt.md` |
| 4. 视觉资产侦察 | 判断必须保留、可搜索、可生成或应降级的视觉资产 | Evidence Map、资产清单 | `visual_asset_plan.json` | `visual_asset_scout.prompt.md` |
| 5. 蒸馏参考模板 | 将参考视觉文档转成可执行模板包；没有参考模板时跳过 | HTML/PPT/设计参考 | Design Tokens、布局、图片槽位、校验规则 | `template_distiller.prompt.md`、`template_distiller_editorial_magazine.prompt.md`、`template_distiller_swiss.prompt.md` |
| 6. 分析模板能力 | 明确模板可用组件、布局、回退策略和遵循规则 | 模板包 | 模板能力描述、注册配方 | `template_analyzer.prompt.md` |
| 7. 规划整份汇报 | 确定受众、核心结论、叙事顺序、页面角色和布局路由 | Evidence Map、模板能力 | `deck_blueprint.json` | `deck_director.prompt.md`、`narrative_architect.prompt.md`、`executive_message_editor.prompt.md`、`layout_router.prompt.md` |
| 8. 校验来源覆盖 | 检查输入章节、关键事实和必选资产是否进入页面计划 | Blueprint、Evidence Map | 来源覆盖报告 | 无独立 Prompt；由 `source_coverage_verifier.py` 执行 |
| 9. 凝练标题 | 生成候选标题并选择结论先行、可演示的推荐标题 | Blueprint、页面证据 | `title_refine_ir.json` | `title_refiner.prompt.md` |
| 10. 生成逐页 Brief | 把每页内容、证据、视觉优先级和硬约束写成页面合同 | Blueprint、标题、模板配方 | `slide_brief_ir.json`、页面视觉计划 | `slide_brief.prompt.md`、`page_visualization_planner.prompt.md` |
| 11. 处理视觉资产 | 决定复用、生成、编辑、替代或省略图片，并生成动作清单 | Visual Asset Plan、Slide Brief | `visual_asset_brief.json`、生成资产 | `visual_asset_director.prompt.md` |
| 12. 拼装页面组件 | 将内容、图表、SmartArt、连接线和注释组装成可渲染 IR | Slide Brief、模板配方、资产 | `component_ir.json`、`slide_composition_ir.json`、Speaker Notes | `component_assembly.prompt.md`、`dataviz_specialist.prompt.md`、`speaker_notes.prompt.md` |
| 13. 质量门与修复回路 | 检查内容缺失、文本拥挤、越界、连接线、视觉一致性；失败时生成修复并复检 | Composition IR、渲染结果 | 质量报告、`repair_audit.json`、修复后的 IR | `page_quality_critic.prompt.md`、`typography_readability_critic.prompt.md`、`visual_consistency_critic.prompt.md`、`repair_planner.prompt.md`、`layout_repair.prompt.md` |
| 14. 汇总最终 JSON | 只合并通过质量门的页面及全局元数据 | 所有批准的 IR 与报告 | `final_deck_json.json` | `final_json_assembler.prompt.md` |
| 15. 渲染与交付 | 求解坐标，生成 HTML、PPTX、PDF，并执行交付级基准检查 | Final Deck JSON、模板资源 | `delivery/`、验证报告、产物索引 | 无独立 Prompt；由 Solver、Compiler 和 Verifier 执行 |

### Prompt 节点与职责

Prompt 文件统一位于 `skills/ppt-json-authoring/prompts/`。当前共有 27 个注册节点、26 个独立 Prompt 文件，其中二次质量复检会复用 `page_quality_critic.prompt.md`。下表列出全部节点；“当前实现”用于说明它在默认确定性流水线中的落地方式。

| 阶段 | 原子节点 | Prompt 文件名 | 作用 | 当前实现 |
| --- | --- | --- | --- | --- |
| 全局治理 | `global_charter` | [`global_charter.prompt.md`](skills/ppt-json-authoring/prompts/global_charter.prompt.md) | 规定来源真实性、禁止占位符、模板优先级、质量门和交付硬约束 | 规则嵌入运行契约，不单独调用 |
| 模板 | `template_distiller` | [`template_distiller.prompt.md`](skills/ppt-json-authoring/prompts/template_distiller.prompt.md) | 从通用参考材料提取视觉语法并生成机器可读模板文档 | 有新参考模板时执行 |
| 模板 | `template_distiller_editorial_magazine` | [`template_distiller_editorial_magazine.prompt.md`](skills/ppt-json-authoring/prompts/template_distiller_editorial_magazine.prompt.md) | 提取编辑杂志型版式、图文层级和留白规则 | 对应风格模板蒸馏时执行 |
| 模板 | `template_distiller_swiss` | [`template_distiller_swiss.prompt.md`](skills/ppt-json-authoring/prompts/template_distiller_swiss.prompt.md) | 提取 Swiss 风格网格、字体、色彩、组件和拓扑规则 | 当前默认读取预构建 Swiss 模板包 |
| 模板 | `template_analyzer` | [`template_analyzer.prompt.md`](skills/ppt-json-authoring/prompts/template_analyzer.prompt.md) | 分析模板能力、图片槽位、注册布局、回退策略和校验边界 | 由模板注册表和机器可读模板文档落实 |
| 材料 | `material_inventory` | [`material_inventory.prompt.md`](skills/ppt-json-authoring/prompts/material_inventory.prompt.md) | 盘点输入文件、章节、表格、附件及缺失信息 | 默认执行 |
| 材料 | `evidence_mapping` | [`evidence_mapping.prompt.md`](skills/ppt-json-authoring/prompts/evidence_mapping.prompt.md) | 把结论、数字、事实和资产绑定到精确来源 | 默认执行 |
| 材料 | `visual_asset_scout` | [`visual_asset_scout.prompt.md`](skills/ppt-json-authoring/prompts/visual_asset_scout.prompt.md) | 识别核心实体、必用图片、可搜索资产、生成需求和安全回退 | 默认执行 |
| 材料 | `asset_extraction` | [`asset_extraction.prompt.md`](skills/ppt-json-authoring/prompts/asset_extraction.prompt.md) | 从文档与附件提取图片、截图、表格等可复用资产 | 默认执行 |
| 整体规划 | `deck_director` | [`deck_director.prompt.md`](skills/ppt-json-authoring/prompts/deck_director.prompt.md) | 定义受众、核心结论、页数、章节和页面角色 | 默认执行 |
| 整体规划 | `layout_router` | [`layout_router.prompt.md`](skills/ppt-json-authoring/prompts/layout_router.prompt.md) | 将语义页面类型路由到已注册模板配方 | 作为 Blueprint 和模板路由逻辑执行 |
| 整体规划 | `narrative_architect` | [`narrative_architect.prompt.md`](skills/ppt-json-authoring/prompts/narrative_architect.prompt.md) | 设计从问题、证据、判断到行动的叙事顺序 | 当前由确定性规划逻辑覆盖 |
| 整体规划 | `executive_message_editor` | [`executive_message_editor.prompt.md`](skills/ppt-json-authoring/prompts/executive_message_editor.prompt.md) | 将内容改写为管理层可决策的结论、风险和行动语言 | 当前由标题与结构化创作规则覆盖 |
| 页面规划 | `title_refiner` | [`title_refiner.prompt.md`](skills/ppt-json-authoring/prompts/title_refiner.prompt.md) | 生成候选标题、推荐标题和可富文本渲染的标题片段 | 默认执行 |
| 页面规划 | `slide_brief` | [`slide_brief.prompt.md`](skills/ppt-json-authoring/prompts/slide_brief.prompt.md) | 为每页定义内容、证据、必显数字、必用资产和验收条件 | 默认执行 |
| 页面规划 | `page_visualization_planner` | [`page_visualization_planner.prompt.md`](skills/ppt-json-authoring/prompts/page_visualization_planner.prompt.md) | 将页面内容转换为视觉层次、图表/图形选择和视觉占比 | 默认执行 |
| 视觉资产 | `visual_asset_director` | [`visual_asset_director.prompt.md`](skills/ppt-json-authoring/prompts/visual_asset_director.prompt.md) | 决定资产复用、生成、编辑、搜索或省略，并生成动作清单 | 默认执行；是否生图由图片模式决定 |
| 页面生产 | `component_assembly` | [`component_assembly.prompt.md`](skills/ppt-json-authoring/prompts/component_assembly.prompt.md) | 在模板配方约束内组装文本、形状、图片、图表和连接线 | 默认执行 |
| 页面生产 | `dataviz_specialist` | [`dataviz_specialist.prompt.md`](skills/ppt-json-authoring/prompts/dataviz_specialist.prompt.md) | 选择图表类型，校验数值、单位、标签、来源与洞察表达 | 数据页条件执行；当前部分由组件规则落实 |
| 页面生产 | `speaker_notes` | [`speaker_notes.prompt.md`](skills/ppt-json-authoring/prompts/speaker_notes.prompt.md) | 把不应挤入页面的解释、来源和演讲提示移入备注 | 默认执行 |
| 质量 | `page_quality_critic` | [`page_quality_critic.prompt.md`](skills/ppt-json-authoring/prompts/page_quality_critic.prompt.md) | 检查占位符、重复、证据缺失、视觉不足和页面硬失败 | 预渲染及渲染后执行 |
| 质量 | `typography_readability_critic` | [`typography_readability_critic.prompt.md`](skills/ppt-json-authoring/prompts/typography_readability_critic.prompt.md) | 检查字号、行数、密度、可读性和文本拥挤 | 由质量验证器落实 |
| 质量 | `visual_consistency_critic` | [`visual_consistency_critic.prompt.md`](skills/ppt-json-authoring/prompts/visual_consistency_critic.prompt.md) | 检查色彩、字体、间距、页面框架和模板一致性 | 由模板与品牌验证器落实 |
| 修复 | `repair_planner` | [`repair_planner.prompt.md`](skills/ppt-json-authoring/prompts/repair_planner.prompt.md) | 将质量问题转成有优先级、可执行、可审计的修复计划 | 仅质量失败时执行 |
| 修复 | `layout_repair` | [`layout_repair.prompt.md`](skills/ppt-json-authoring/prompts/layout_repair.prompt.md) | 执行重排、缩减、移动、补数、改线和资产适配 | 仅质量失败时执行 |
| 修复 | `page_quality_critic_second_pass` | [`page_quality_critic.prompt.md`](skills/ppt-json-authoring/prompts/page_quality_critic.prompt.md) | 使用同一质量标准复检修复后的页面，防止降低门槛放行 | 仅发生修复时执行 |
| 汇总 | `final_json_assembler` | [`final_json_assembler.prompt.md`](skills/ppt-json-authoring/prompts/final_json_assembler.prompt.md) | 汇总已批准的页面、模板、品牌、资产和备注为最终 Deck JSON | 默认执行 |

> 注册表的唯一来源是 `skills/ppt-json-authoring/atomic_registry.yaml`。新增、删除或重命名 Prompt 时，应同步更新注册表、`SKILL.md` SOP 和覆盖测试。

## 快速开始

### 1. 环境要求

- Python 3.11+
- Node.js 与 npm
- Chromium（仅导出 PDF 时需要）

### 2. 安装依赖

```powershell
git clone <your-repository-url>
cd report-takt

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .

npm install
```

如需导出 PDF，请额外安装 Playwright：

```powershell
pip install playwright
playwright install chromium
```

### 3. 运行示例

生成默认 HTML 演示文稿：

```powershell
python -m core.orchestration.pipeline `
  --input tests/fixtures/golden_cases/method_to_implementation/input_content.md
```

生成 HTML 与可编辑 PPTX：

```powershell
python -m core.orchestration.pipeline `
  --input tests/fixtures/golden_cases/method_to_implementation/input_content.md `
  --output-mode practical_pptx `
  --delivery-target pptx
```

使用 Swiss Theme 严格模式并导出 PPTX：

```powershell
python -m core.orchestration.pipeline `
  --input tests/fixtures/golden_cases/method_to_implementation/input_content.md `
  --template-id swiss-theme `
  --adherence-mode strict `
  --delivery-target pptx
```

运行完成后，终端会输出本次任务的运行目录和验证结果。

## 输出目录

每次执行都会在 `outputs/<run-id>/` 下创建独立目录：

```text
outputs/<run-id>/
├─ delivery/                         # 最终交付文件
│  ├─ index.html
│  ├─ deck.pptx                  # 请求 PPTX 时生成
│  └─ export.pdf                 # 请求 PDF 时生成
├─ agent_workspace/                  # 内容理解、规划和页面生产
│  ├─ content_ir.json
│  ├─ source_manifest.json
│  ├─ source_assets.json
│  ├─ evidence_map.json
│  ├─ fact_table.json
│  ├─ deck_blueprint.json
│  ├─ title_refine_ir.json
│  ├─ visual_asset_plan.json
│  ├─ page_visualization_plan.json
│  ├─ slide_briefs/                  # 逐页内容与视觉合同
│  ├─ page_reviews/                  # 预渲染逐页质量审查
│  ├─ speaker_notes/                 # 逐页备注
│  ├─ component_ir.json
│  ├─ slide_composition_ir.json
│  ├─ source_coverage_validation.json
│  └─ final_deck_json.json
├─ renderer/                         # 布局、渲染、修复和交付校验
│  ├─ layout_ir.json
│  ├─ verification_report.json
│  ├─ page_quality_review.json
│  ├─ page_quality_review.final.json
│  ├─ layout_repair.json             # 发生修复时记录修复计划
│  ├─ repair_audit.json
│  ├─ delivery_quality_benchmark.json
│  └─ pptx_structure_verification.json  # 请求 PPTX 时生成
├─ trace_logs/
│  ├─ env_report.json
│  ├─ expert_runtime_trace.json       # 每个原子节点的执行/跳过状态
│  ├─ prompt_coverage_report.json
│  └─ validator_logs/                 # 各 IR 的 JSON Schema 校验结果
├─ run_context.json
├─ company_ir.json
├─ brand_chrome_ir.json
├─ template_package.json
├─ registered_layouts.json
├─ topology_recipes.json
├─ page_pattern_registry.json
├─ industry_recipe_sets.json
├─ artifact_manifest.json            # 产物及依赖关系清单
├─ artifact_index.json               # 可查询的产物索引
├─ render_cache_manifest.json
└─ cost_report.json                  # 模型、图片任务与成本记录
```

实际文件会随交付目标、模板和是否触发修复而变化。例如未请求 PPTX 时不会产生 `deck.pptx`，首轮质量检查通过时也不会产生第二轮质量报告。

> `outputs/` 已加入 `.gitignore`，不会默认提交到 Git 仓库。

## 常用参数

| 参数 | 可选值 | 说明 |
| --- | --- | --- |
| `--input` | 文件路径 | 输入文档，支持 MD、TXT、DOCX |
| `--output-mode` | `beautiful_html` / `practical_pptx` | 偏网页视觉或偏 PPTX 可编辑性 |
| `--delivery-target` | `html` / `pptx` / `pdf` | 可重复指定多个交付目标 |
| `--template-id` | `baseline_default` / `swiss-theme` | 显式选择模板 |
| `--style-request` | 自然语言 | 根据风格描述选择模板 |
| `--adherence-mode` | `strict` / `adaptive` / `inspired` | 控制模板遵循程度 |
| `--agent-platform` | `codex` / `generic` | 指定图片生成路由环境 |
| `--image-mode` | `auto` / `off` / `offer` / `on` | 控制图片生成行为 |
| `--company-id` | 公司配置 ID | 选择企业品牌配置 |

查看完整命令说明：

```powershell
python -m core.orchestration.pipeline --help
```

## 模板遵循模式

- `strict`：只允许使用模板已注册的版式配方与组件组合
- `adaptive`：优先使用已注册配方，必要时采用模板声明的回退方案
- `inspired`：保留主题令牌与品牌框架，同时允许更自由的页面组合

模板包位于 `templates/`，其中机器可读的设计令牌、版式注册表和拓扑配方会直接参与运行时决策。

## 图片生成配置

不配置 API Key 时，核心流水线和测试仍可使用确定性回退正常运行。如需由通用 Agent 自动生成图片，可复制环境变量模板：

```powershell
Copy-Item .env.example .env
```

随后在 `.env` 中填写：

```dotenv
AIHUBMIX_API_KEY=<your-key>
AIHUBMIX_BASE_URL=https://aihubmix.com/v1
AIHUBMIX_IMAGE_MODEL=gpt-image-2
```

启用图片生成：

```powershell
python -m core.orchestration.pipeline `
  --agent-platform generic `
  --image-mode on `
  --template-id swiss-theme
```

API Key 与图片 Base64 数据不会写入产物清单或日志。请勿将本地 `.env` 提交到 GitHub。

## 项目结构

```text
report-takt/
├─ README.md                          # 项目说明、SOP 与使用指南
├─ PROBLEM_RESOLUTION_PLAN.md         # 当前问题收敛与实施计划
├─ pyproject.toml                     # Python 包、依赖及测试配置
├─ package.json                       # Node/PPTX 编译依赖与脚本
├─ package-lock.json
├─ .env.example                       # 图片服务环境变量示例
│
├─ config/
│  ├─ default.yaml                    # 流水线默认配置
│  ├─ company/
│  │  ├─ default.brand_chrome_ir.json # 默认页眉、页脚和品牌框架
│  │  └─ saic_volkswagen.company_ir.json
│  ├─ model_profiles/
│  │  └─ openai.yaml                  # 模型能力与调用配置
│  └─ output_profiles/
│     ├─ beautiful_html.json           # HTML 视觉优先
│     └─ practical_pptx.json           # PPTX 可编辑性优先
│
├─ core/
│  ├─ ingestion/
│  │  ├─ readers.py                   # 按扩展名分派读取器
│  │  ├─ markdown_reader.py           # MD/TXT 输入规范化
│  │  └─ docx_reader.py               # DOCX 段落、表格、图片和关系读取
│  ├─ orchestration/
│  │  ├─ pipeline.py                  # CLI 入口与端到端总编排
│  │  ├─ agent_workspace.py           # 内容规划和原子节点工作区
│  │  ├─ deterministic_authoring.py   # 可重复的基础页面创作逻辑
│  │  ├─ structured_slide_authoring.py # 结构化文档逐页创作
│  │  ├─ expert_authoring.py          # 专家规则注入
│  │  ├─ semantic_classifier.py       # 页面语义识别与模式路由
│  │  ├─ visual_asset_director.py     # 视觉资产决策与动作清单
│  │  ├─ image_generation_executor.py # Codex/AiHubMix 图片任务执行
│  │  ├─ final_json_assembler.py      # Final Deck JSON 汇总
│  │  ├─ render_pipeline.py           # 布局、渲染、复检和交付
│  │  ├─ repair_engine.py             # 结构化自动修复
│  │  ├─ runtime_trace.py             # 原子节点运行轨迹
│  │  └─ env_loader.py                # 安全加载本地环境变量
│  ├─ ir/
│  │  ├─ validators.py                # JSON Schema 校验入口
│  │  └─ schemas/                     # 所有机器可读 IR 契约
│  │     ├─ content_ir.schema.json
│  │     ├─ evidence_map.schema.json
│  │     ├─ deck_blueprint.schema.json
│  │     ├─ slide_brief_ir.schema.json
│  │     ├─ slide_intent_ir.schema.json
│  │     ├─ component_ir.schema.json
│  │     ├─ slide_composition_ir.schema.json
│  │     ├─ layout_ir.schema.json
│  │     ├─ final_deck_json.schema.json
│  │     ├─ page_quality_report.schema.json
│  │     ├─ repair_audit.schema.json
│  │     ├─ expert_runtime_trace.schema.json
│  │     └─ delivery_quality_benchmark.schema.json
│  ├─ templates/
│  │  ├─ registry.py                  # 模板选择、加载与遵循模式
│  │  ├─ page_patterns.py             # 通用页面模式注册
│  │  └─ industry_recipes.py          # 行业页面配方注册
│  ├─ components/
│  │  ├─ catalog.json                 # 组件目录
│  │  ├─ dataviz_specs.json           # 数据可视化规格
│  │  ├─ smartart_specs.json          # SmartArt 规格
│  │  └─ pptx_mapping.json            # HTML/IR 到 PPTX 的映射
│  ├─ solvers/
│  │  └─ layout_solver.py             # 组件坐标、尺寸与布局求解
│  ├─ compilers/
│  │  ├─ html_renderer.py             # HTML 演示文稿渲染
│  │  ├─ pptx_compiler.ts             # PPTX 原生对象编译源文件
│  │  ├─ pptx_compiler.js             # 可直接执行的 PPTX 编译器
│  │  └─ pdf_exporter.py              # Chromium/Playwright PDF 导出
│  ├─ verifier/
│  │  ├─ source_coverage_verifier.py  # 来源和章节覆盖校验
│  │  ├─ template_recipe_verifier.py  # 模板配方合法性校验
│  │  ├─ company_lock_verifier.py     # 企业品牌锁定校验
│  │  ├─ composition_verifier.py      # 组件组合校验
│  │  ├─ bbox_verifier.py             # 越界、重叠和连接线检查
│  │  ├─ rendered_chrome_verifier.py  # 渲染后的品牌框架检查
│  │  ├─ page_quality_verifier.py     # 页面内容与视觉硬门禁
│  │  ├─ pptx_structure_verifier.py   # PPTX 可编辑结构检查
│  │  └─ delivery_quality_benchmark.py # 最终交付评分与放行判定
│  └─ storage/
│     ├─ artifact_store.py             # 产物存储抽象
│     ├─ local_fs_store.py             # 本地文件系统实现
│     └─ remote_object_store.py        # 远程对象存储适配接口
│
├─ templates/
│  ├─ baseline/
│  │  ├─ baseline_ppt_design_system.html
│  │  ├─ design_tokens.json
│  │  ├─ template_parameters.json
│  │  └─ index.md
│  ├─ distilled/
│  │  └─ swiss-theme/
│  │     ├─ template_manifest.json
│  │     ├─ design_tokens.json
│  │     ├─ registered_layouts.json
│  │     ├─ topology_recipes.json
│  │     ├─ component_variants.json
│  │     ├─ image_slots.json
│  │     ├─ validation_rules.json
│  │     └─ preview.html
│  ├─ page_patterns.json               # 通用企业页面模式
│  └─ industry_recipe_sets.json        # 多行业页面配方
│
├─ skills/
│  ├─ ppt-json-authoring/              # 面向 Agent 的技能文档
│  │  ├─ SKILL.md                      # 完整创作 SOP
│  │  ├─ atomic_registry.yaml          # 原子节点与 Prompt 唯一注册表
│  │  ├─ agents/openai.yaml            # Agent 配置
│  │  ├─ prompts/                      # 27 个注册节点使用的 Prompt
│  │  ├─ references/                   # 质量、模板、图片和交付契约
│  │  └─ scripts/                      # Prompt/模板/JSON 审计脚本
│  ├─ ppt_json_authoring/              # 可导入的 Python 运行时包
│  │  └─ prompts_runtime.py            # Prompt 加载与运行时注入
│  └─ ppt_json_authoring_runtime.py
│
├─ scripts/
│  └─ build_runtime_template_packages.py # 构建运行时模板包
│
├─ tests/
│  ├─ test_pipeline.py                 # HTML/PPTX/PDF 端到端测试
│  ├─ test_structured_authoring.py     # 结构化多页创作与语义路由
│  ├─ test_template_runtime.py         # 模板、页面模式和严格遵循
│  ├─ test_prompt_coverage.py          # Prompt 注册与 SOP 覆盖
│  ├─ test_page_quality_verifier.py    # 页面质量硬门禁
│  ├─ test_repair_loop.py              # 自动修复与二次复检
│  ├─ test_visual_quality_runtime.py   # 图片路由与视觉运行时
│  ├─ test_industry_regressions.py     # 多行业回归
│  ├─ test_expert_prompt_injection.py  # 专家规则注入
│  ├─ test_distilled_theme_docs.py     # 蒸馏模板文档
│  └─ fixtures/                        # 黄金样例、结构化 Deck 和行业样例
│
├─ doc/
│  ├─ problem.md                       # 原始问题记录
│  ├─ AI_PPT_GENERATOR_FINAL_PRD_ATOMIC_SKILL_REFACTORED.md
│  ├─ baseline_ppt_design_system.html  # 参考设计文档
│  ├─ editorial_magazine_theme.html
│  ├─ swiss_theme.html
│  ├─ files/                           # 输入附件
│  ├─ history/                         # 历史方案与记录
│  └─ 20260618problem_summerize/       # 阶段问题汇总
│
├─ outputs/                            # 每次运行的独立产物目录，Git 忽略
├─ tmp/                                # 临时文件，Git 忽略
└─ node_modules/                       # Node 依赖，Git 忽略
```

## 测试

```powershell
python -m unittest discover -s tests -p "test*.py" -v
```

当前测试覆盖文档读取、HTML/PPTX/PDF 交付、模板约束、图片生成路由、并发重试、品牌锁定和视觉质量门禁。

当前基线为 **54 项测试全部通过**。测试还覆盖 Prompt/SOP 注册一致性、来源覆盖、结构化多页创作、行业配方、页面质量硬门禁、自动修复和修复后二次复检。

## 当前阶段

项目已经从三页 MVP 验证推进到可重复运行的本地完整流水线：

- 支持结构化多页企业文档生成，不再限于三个示例页面
- 已注册管理摘要、挑战、选项比较、方法路径、时间线、架构、KPI、风险、实施路线等通用页面模式
- 已加入多行业页面配方、来源覆盖门禁、Prompt 运行轨迹和交付质量基准
- 已完成真实 18 页业务文档及附件的 HTML、可编辑 PPTX、PDF 回归验证
- 自动修复回路最多执行两轮，修复后必须使用同一质量标准重新检查
- 当前测试基线为 54 项全部通过

当前仍有三项属于可继续增强、但不阻塞本地交付的能力：

- `remote_object_store.py` 目前是适配接口，接入具体云对象存储时仍需实现供应商逻辑
- 网络图片搜索只生成带版权约束的搜索请求与安全回退，不会自动下载未经确认的第三方资产
- 交付美学评分目前基于结构化与启发式指标，后续可再接入像素级视觉模型或人工评审闭环

## 参与贡献

欢迎通过 Issue 提交问题或建议，也可以 Fork 仓库并发起 Pull Request。提交前请确保：

1. 不包含 `.env`、API Key 或内部敏感文档
2. 不提交 `outputs/`、`node_modules/` 等生成目录
3. 新增功能具备相应测试，且现有测试全部通过
4. 模板或 IR 变更同步更新对应契约与验证规则

---

<div align="center">

如果这个项目对你有帮助，欢迎在 GitHub 上点一个 Star。

</div>
