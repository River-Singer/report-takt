# 生图 Provider 配置与缺密钥交互

## Provider 路由

- Codex：使用内置 imagegen，不需要 AiHubMix API Key。
- 非 Codex：使用 AiHubMix，密钥名为 `AIHUBMIX_API_KEY`，从项目 `.env` 或进程环境读取。

## 缺密钥时的强制交互

非 Codex 环境检测不到有效密钥时：

1. 不得静默关闭配图，也不得立即报错终止整份汇报。
2. 询问用户：“当前未配置 AiHubMix API Key，是否需要为本次汇报生成配图？”
3. 用户选择“不需要配图”：
   - 设置 image mode 为 `off`。
   - 将待生成资产标记为 `omit`。
   - 继续完成无图或代码原生图形版本。
4. 用户选择“需要配图”：
   - 通过运行平台支持的安全 secret/credential 输入对话框收集密钥。
   - Agent 调用 `core.orchestration.env_loader.save_env_secret()` 写入项目 `.env`。
   - 以 image mode `on` 重新进入配图和渲染流程。

## 安全规则

- 不得要求用户在普通聊天消息中粘贴完整密钥。
- 不得回显密钥，也不得写入 JSON、Artifact Store、日志、命令行参数、错误信息或最终回复。
- 如果当前运行平台没有安全敏感输入控件，应指导用户自行在本地 `.env` 写入 `AIHUBMIX_API_KEY=...`，不得退化为明文聊天收集。
- `.env` 必须由 `.gitignore` 排除。
- 安全写入助手只返回更新的键名和文件路径，不返回密钥值。

