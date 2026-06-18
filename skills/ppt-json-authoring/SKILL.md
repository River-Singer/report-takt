---
name: ppt-json-authoring
description: 将企业汇报材料、Word 文档、表格、图片、截图、旧 PPT 或会议笔记转换为模板锁定的 final_deck_json，并持久化中间产物。Use when Codex 需要创建、修改、继续、检查或修复企业 PPT/汇报材料；默认只交付 HTML，用户要求时再交付 PPTX/PDF；在 Codex 环境中可按配图契约生成内容区配图。
---

# PPT JSON Authoring

使用本 skill 将杂乱的业务材料转成可复用、可检查、可渲染的 `final_deck_json`。本 skill 面向云端 Agent 和本地 Codex 双环境：不得依赖固定本地路径保存状态，所有中间产物都必须通过 Artifact Store 记录和复用。

## 核心规则

- Prompt 权威顺序：用户明确要求 > 通用规则类 prompt > Company Chrome / JSON / Artifact / 事实安全硬约束 > 注册页面模式与组件契约 > 风格化 prompt。Swiss、杂志或其他风格 prompt 只能控制视觉 token，不能覆盖证据保真、页面语法、可读性和质量门。
- `page_quality_critic` 的 P0/P1 是绝对打回项：必须进入 `layout_repair`、目标原子 skill 或重新规划阶段，重新生成受影响页面并执行二次评审。未关闭的 P0/P1 不得进入 final JSON 或 delivery。
- 默认交付物是 `index.html`。
- 仅当用户明确要求时才把 PPTX/PDF 放进交付目录；后台校验或缓存可生成，但必须标记 `deliver_to_user=false`。
- 渲染只读取 `final_deck_json`；渲染阶段不得让 AI 临时补内容。
- 保留并登记中间产物：`source_manifest`、`source_assets`、`visual_asset_briefs`、`evidence_map`、`deck_blueprint`、`slide_brief_ir`、`page_quality_review`、`slide_composition_ir`、`component_ir`、`speaker_notes_ir` 和 `final_deck_json`。
- 云端模式只能通过 `artifact_id`、逻辑路径和 manifest 元数据定位文件，不得要求本地绝对路径。
- 若用户提供参考模板、开源模板或旧 PPT 作为风格经验，必须先蒸馏其版式纪律和校验方法，再映射回企业基线模板；不得直接套用参考模板外观。
- 企业页眉、页脚、页码、Logo、保密级别和公司固定文本来自 company/chrome 配置，任何参考模板或风格蒸馏都不得覆盖。
- 每页必须绑定注册版式 `template_layout_id`，HTML 预览必须写入 `data-layout`；不能临时发明页面结构。
- 图片、截图和 Codex 生成配图必须绑定 `image_slot_id`，且不得包含页眉、页脚、页码、Logo 或保密文本。
- 可能变化的外部事实必须标记 `needs_web_search=true`；使用外部事实时必须作为 evidence ref 存档。
- 内容策划遵循 `references/consulting_report_editor_contract.md`，将杂乱材料重构为管理层决策型汇报，并区分内部事实、外部事实、推论和建议。
- 页面规划遵循 `references/ppt_page_author_contract.md`，正文页优先复合信息结构，并检查密度、单拓扑风险、证据资产、正页/讲稿分离和 PPTX 可实现性。
- 专家契约的优先级低于 Company Chrome、JSON/Artifact 契约、模板硬约束和注册 recipe；不得借专家建议自由发明版式或组件。
- 当材料包含明确的 `Slide N`、页标题、章节页或等价页级结构时，必须逐页解析并保持覆盖：每个来源页至少对应一个 `deck_blueprint` 页面，禁止退化为固定样例页或仅抽取少数摘要页。
- 在渲染前运行来源覆盖率门禁。来源页数、页 ID 或关键章节未覆盖时必须阻断，不得把默认 3 页演示结果作为正式交付。
- 优先使用仓库内正式流水线和 skill 自带脚本。Agent 可以编写代码诊断或修复运行时能力，但不得用 `outputs/` 下的一次性脚本绕过正式 IR 流程；发现通用能力缺口时，应修改可复用模块、补充测试并重新执行完整流水线。
- 非 Codex 环境且 `.env` 缺少 `AIHUBMIX_API_KEY` 时，不得静默关闭配图：先询问用户是否需要。用户选择不需要则以 `image mode=off` 继续；选择需要则通过安全敏感输入对话框收集，由 Agent 写入 `.env` 后以 `image mode=on` 继续。禁止在普通聊天、日志、JSON 或命令行参数中传递密钥。

## 工作流

1. 建立运行上下文：
   - 设置 `runtime_env` 为 `local_agent` 或 `cloud_agent`。
   - 除非用户明确要求 PPTX/PDF，否则 `requested_delivery_targets=["html"]`。
   - 创建或加载 `artifact_manifest.json`、`artifact_index.json` 和 `render_cache_manifest.json`。

2. 盘点材料：
   - 提取文本、表格、图片、截图、嵌入图表、旧页结构和用户目标。
   - 检测 `Slide N`、页标题、章节标题等显式页级结构，记录 `authoring_mode` 和 `expected_slide_count`。
   - 输出 `source_manifest.json` 和 `source_assets.json`。

3. 建立证据映射：
   - 将数字、判断、图片、表格、决策建议和风险绑定到来源。
   - 输出 `evidence_map.json` 和 `fact_table.json`。

4. 执行视觉资产侦察：
   - 运行 `visual_asset_scout`，识别专有名词、品牌、软件、截图、图表、关系图和所有用户素材。
   - 对关系、流程、预算、竞品、系统截图、平台分布、架构和决策证据判断 `must_preserve`。
   - 输出 `visual_asset_plan.json`；must-preserve 素材不得被文字卡片替代。

5. 蒸馏参考模板（仅在存在参考模板/开源模板/旧 PPT 时执行）：
   - 按 `references/enterprise_template_distillation_sop.md` 抽取可借鉴原则、禁用模式和企业模板 delta。
   - 多风格项目必须拆成独立标准模板文档，例如 `editorial_magazine_theme.html` 和 `swiss_theme.html`；禁止生成中间索引 HTML。
   - 最终模板必须以 baseline 为完整骨架，结构签名完全一致；不得重写为缩水版文档。
   - baseline 同构是覆盖下限，不是视觉目标；禁止只复制 baseline 后替换颜色、字体、圆角和名称。
   - 必须逐项提炼标题/文本层级、文本框/段落、栅格/安全区、PPTX 映射、排版阶层、原子组件、网格容器、容量、SmartArt、company chrome、数据可视化、表格、颜色和适用场景。
   - 必须提炼整页拓扑组合语法，解释参考模板如何组合组件、为什么这样组合、适用条件、容量、fallback 和 PPTX 映射。
   - 最终 HTML 必须通过零噪音检查，不得包含来源项目、源码路径、Style A/B、蒸馏过程、版本对比或调试信息。
   - 输出 `distillation_report.json`、`enterprise_template_delta.json`、`template_signature_manifest.json`、`topology_composition_grammar.json`、`structure_coverage_report.json` 和 `distillation_sop.json`。
   - 必须保留企业白底正文和 company chrome，参考模板不得覆盖页眉页脚、Logo、页码或保密文本。

6. 分析模板能力：
   - 先由 Template Resolver 将用户风格请求解析为 `template_id` 和 `adherence_mode`；例如“瑞士风格”映射为 `swiss-theme`。
   - 运行时加载 `templates/distilled/<template-id>/` 的机器可读模板包；HTML 规范文档只用于预览与验收，不在每次生成时临时解析。
   - 读取 `template_capability_manifest` 或 `template_parameters`。
   - 只使用注册组件、注册版式、注册图片 slot 和企业 chrome。
   - 若模板无法承载内容，返回 `needs_template_capability=true`，不得硬凑。

7. 规划整份汇报：
   - 输出 `deck_blueprint.json`，包括受众、场景、决策目标、叙事线、页数范围和页面角色。
   - 若来源存在显式页级结构，逐页生成 blueprint；允许重构表达，但不得静默丢页或替换为内置样例。
   - 专家组先给出 `page -> semantic primitives -> information priority -> required assets -> content pressure`。
   - Layout Router 再从模板包中选择 `template_layout_id` / `recipe_id`；专家组不得覆盖配方的组件组合。

8. 校验来源覆盖：
   - 输出 `source_coverage_validation.json`。
   - 比较来源页数、来源页 ID 与 `deck_blueprint` 页面。
   - 存在缺页、额外样例页或页数不一致时立即阻断。

9. 凝练标题：
   - 运行 `title_refiner`，把主题名改成管理层判断句、建议句、证据句或行动句。
   - 标题最多两行；输出候选标题、推荐标题和强调分段。

10. 生成页面 brief 与视觉计划：
   - 运行 `slide_brief`，写入证据形态、must-use assets、must-show numbers、required visual layers 和 forbidden degradation。
   - 运行 `page_visualization_planner`，先选通用 `page_pattern`，再映射模板视觉 token；不得直接用 Swiss 卡片布局替代业务页面语法。
   - 标准正文页视觉面积目标不低于 45%，rich 不低于 55%，dense 不低于 60%；复杂页至少 4–6 个非 Chrome 组件或等价视觉节点。

11. 生成或复用视觉资产：
   - 对缺失但有价值的配图，输出 `visual_asset_briefs.json`。
   - 安装在 Codex 且 `imagegen` 可用时，可按 `references/codex_image_generation.md` 生成内容区配图。
   - 配图只作为内容资产，不得生成 PPT 边框、页眉页脚、Logo、页码或公司固定文本。
   - 非 Codex 且未配置 AiHubMix 密钥时，暂停生图分支并输出用户决策请求；不需要则跳过，需要则安全配置密钥后继续。

12. 拼装组件：
   - 只使用模板注册的组件、变体、版式家族和 slot。
   - strict 模式只允许把内容绑定到 recipe slot；任何 recipe 外组件必须阻断。
   - 输出 `slide_composition_ir.json`、`component_ir.json`、必要时输出 `chart_ir.json`、`speaker_notes_ir.json`。

13. 运行质量门与修复回路：
   - 在组件拼装和渲染后运行 `page_quality_critic`、`typography_readability_critic` 和 `visual_consistency_critic`。
   - P0/P1 必须调用 `layout_repair` 或 `repair_planner`，只修复受影响范围。
   - 修复后重新生成受影响页面，并运行 `page_quality_critic_second_pass`。
   - 二次评审仍有 P0/P1 时阻断交付。

14. 汇总最终 JSON：
   - 合并已通过质量门的产物为 `final_deck_json.json`。
   - 本地可执行时运行 `scripts/validate_final_deck_json.py`。

15. 渲染和交付：
   - 默认渲染 HTML。
   - 仅交付 `requested_delivery_targets` 要求的文件。
   - 后台 PPTX/PDF/截图只进入缓存 manifest，不默认暴露给用户。

## 参考文件

按需读取：

- `references/artifact_contract.md`：中间产物、manifest、缓存和复用规则。
- `references/cloud_runtime_contract.md`：云端 Agent 运行约束。
- `references/final_deck_json_contract.md`：renderer-facing JSON 契约。
- `references/enterprise_template_distillation_sop.md`：参考模板蒸馏、企业化映射和 Codex 配图约束。
- `references/template_manifest_contract.md`：模板能力清单和组件选择规则。
- `references/template_layout_lock.md`：企业汇报注册版式、禁止项和 `data-layout` 规则。
- `references/enterprise_quality_checklist.md`：P0/P1/P2 质量门。
- `references/codex_image_generation.md`：Codex 配图生成和资产入库规则。
- `references/consulting_report_editor_contract.md`：管理层决策型内容编辑、咨询叙事、事实分类与搜索请求规则。
- `references/ppt_page_author_contract.md`：复合页面语法、密度、反单拓扑、图片/SVG 与 PPTX 映射规则。
- `references/image_provider_setup.md`：Codex/AiHubMix 路由、缺密钥用户确认和安全写入 `.env` 规则。

## Prompt / SOP 覆盖

所有 `prompts/*.prompt.md` 必须登记在 `atomic_registry.yaml` 并出现在以下 SOP 阶段；禁止只创建 prompt 文件但不注册、不落盘产物或不进入质量门：

1. 全局前置：`global_charter`
2. 模板蒸馏：`template_distiller`、`template_distiller_editorial_magazine`、`template_distiller_swiss`
3. 模板能力：`template_analyzer`
4. 材料与资产：`material_inventory`、`asset_extraction`、`evidence_mapping`、`visual_asset_scout`
5. 叙事与标题：`deck_director`、`narrative_architect`、`executive_message_editor`、`title_refiner`
6. 页面规划：`layout_router`、`slide_brief`、`page_visualization_planner`、`visual_asset_director`
7. 页面实现：`component_assembly`、`dataviz_specialist`、`speaker_notes`
8. 质量与修复：`page_quality_critic`、`typography_readability_critic`、`visual_consistency_critic`、`layout_repair`、`repair_planner`、`page_quality_critic_second_pass`
9. 汇总交付：`final_json_assembler`

运行前执行 `scripts/audit_prompt_coverage.py`。存在未注册 prompt、registry 引用缺失文件或未进入 SOP 的 prompt 时必须阻断。

## 脚本

- `scripts/validate_final_deck_json.py <final_deck_json.json>`：检查最小渲染契约。
- `scripts/build_distilled_theme_docs.py <baseline.html> <output_dir>`：从 baseline 确定性生成 `editorial_magazine_theme.html` 和 `swiss_theme.html`。
- `scripts/validate_distilled_design_doc.py --profile editorial-magazine|swiss <baseline.html> <distilled.html>`：检查结构同构、命名一致、主题隔离和零噪音规则。
- `scripts/validate_baseline_html.py <index.html>`：检查企业模板 HTML 的版式锁、company chrome、Logo 颜色、线型和图片 slot。
- `scripts/inspect_artifacts.py <artifact_manifest.json>`：汇总中间产物和交付标记。
