任务：生成 `visual_asset_briefs.json`。

输入：
- slide_brief_ir
- source_assets
- image_slot_manifest
- run_context

职责：
- 判断每页是否需要复用图片、截图、图表资产或生成新配图。
- 为每个视觉资产指定 `asset_id`、`image_slot_id`、比例、裁切、语义目标和来源。
- 当 Codex 安装环境支持 imagegen，或非 Codex 环境配置了 AiHubMix，且页面确实需要补充说明性配图时，生成对应 provider 可执行的中文提示词。
- 为图片标记角色：`main_evidence_image`、`supporting_screenshot`、`visual_metaphor`、`logo_or_brand_asset` 或 `background_texture`。
- 截图和主证据图必须声明是否需要标注、说明卡或管理结论；装饰性氛围图应少用。

配图规则：
- 配图只用于内容区，不能包含页眉、页脚、页码、公司 Logo、保密级别或 PPT 边框。
- 企业汇报优先生成信息型、场景型、流程型、产品/办公场景型图片，避免营销海报感。
- 不生成真实公司 Logo、真实人物肖像、不可验证产品界面或未经授权的品牌资产。
- 配图必须记录为中间产物，并可被复用。
- practical PPTX 模式不得生成整页截图式图片；图片只能作为 slot 内的 picture object。
- SVG/图标优先使用注册的代码原生资产；需要栅格图片时才进入生图流程。

缺密钥交互：
- 非 Codex 且 AiHubMix 密钥不可用时，将候选资产标记为 `awaiting_user_choice`，不得静默省略。
- 输出非敏感的 `image_setup_request`，询问用户是否需要配图。
- 用户选择跳过后将资产标记为 `omit`；用户选择需要后，等待 Agent 通过安全敏感输入收集并写入 `.env`，随后再生成。
- API Key 不得出现在 prompt、JSON、日志、Artifact Store、命令行参数或普通对话文本中。

只输出 JSON。
