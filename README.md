<div align="center">

# Report Takt

### 面向企业报告的 AI 演示文稿生成流水线

将 Markdown、纯文本或 Word 文档转换为结构化、可验证的 HTML 演示文稿，并按需导出可编辑 PPTX 与 PDF。

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-PPTX%20编译-339933?logo=nodedotjs&logoColor=white)
![Tests](https://img.shields.io/badge/tests-26%20passed-2EA44F)
![Status](https://img.shields.io/badge/status-MVP-F59E0B)

</div>

---

## 项目简介

Report Takt 是一套 **HTML-first 的企业级 PPT 生成框架**。项目不直接拼接幻灯片，而是先将业务文档转化为多层结构化中间表示（IR），再完成模板匹配、版式求解、渲染和质量校验。

这种设计让内容生产过程更透明，也便于定位版式、品牌规范和交付文件中的问题。

```text
业务文档
  └─> 内容解析与证据提取
       └─> 页面意图与组件规划
            └─> 模板配方与版式求解
                 └─> HTML 渲染与质量校验
                      ├─> HTML
                      ├─> 可编辑 PPTX
                      └─> PDF
```

## 核心能力

- **多格式输入**：支持 `.md`、`.markdown`、`.txt` 和 `.docx`
- **多目标交付**：默认生成 HTML，可按需导出 PPTX、PDF
- **可编辑 PPTX**：优先使用原生文本框、形状和连接线，而非整页图片
- **模板化生成**：内置基础模板与 Swiss Theme，支持严格、适配、灵感三种遵循模式
- **企业品牌约束**：通过 Company IR 与 Brand Chrome IR 固化品牌和页面框架
- **图片生成路由**：支持 Codex 图片任务清单及 AiHubMix 自动生图
- **全链路可追踪**：保留内容、组件、页面意图、布局和验证报告等中间产物
- **自动质量门禁**：检查 JSON 契约、版式边界、品牌规范及 PPTX 结构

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
├─ delivery/                     # 最终交付文件
│  ├─ index.html
│  ├─ deck.pptx                  # 请求 PPTX 时生成
│  └─ export.pdf                 # 请求 PDF 时生成
├─ agent_workspace/              # 内容规划与页面编排中间产物
├─ renderer/                     # 布局、渲染及结构校验结果
├─ trace_logs/                   # 环境与契约验证日志
├─ artifact_manifest.json        # 产物清单
├─ artifact_index.json           # 产物索引
└─ cost_report.json              # 模型调用与成本记录
```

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
├─ core/
│  ├─ ingestion/          # 文档读取与输入规范化
│  ├─ orchestration/      # 主流水线与 Agent 工作区
│  ├─ ir/                 # 中间表示及 JSON Schema
│  ├─ templates/          # 模板解析与配方选择
│  ├─ solvers/            # 版式求解
│  ├─ compilers/          # HTML、PPTX、PDF 编译
│  ├─ verifier/           # 质量与结构校验
│  └─ storage/            # 产物存储与索引
├─ templates/             # 基础模板与蒸馏主题
├─ config/                # 公司、模型及输出配置
├─ skills/                # PPT JSON 创作技能与契约
├─ tests/                 # 单元测试与黄金样例
├─ scripts/               # 模板构建脚本
└─ doc/                   # 产品设计与历史文档
```

## 测试

```powershell
python -m unittest discover -s tests -p "test*.py" -v
```

当前测试覆盖文档读取、HTML/PPTX/PDF 交付、模板约束、图片生成路由、并发重试、品牌锁定和视觉质量门禁。

## 当前阶段

项目目前处于 MVP 阶段，默认确定性工作区主要用于验证三类企业报告页面：

- 多列业务挑战页
- 方法到实施路径页
- 数据洞察页

后续可继续扩展内容规划 Agent、模板蒸馏能力、页面类型和真实模型调用链路。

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
