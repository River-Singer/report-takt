# 云端运行契约

当 skill 运行在云端 Agent，或用户要求继续之前的任务时使用本契约。

## 云端规则

- 不假设本地磁盘存在 `outputs/<run-id>`。
- 通过 `artifact_manifest.json` 和 `artifact_index.json` 读取历史状态。
- 通过 `artifact_id`、逻辑路径或授权 URI 引用文件。
- 使用 `workspace_id`、`owner`、`visibility` 和 retention 元数据隔离工作区。
- 写日志前必须脱敏 key、token、私有 header 和用户隐私。

## 交付规则

- 默认交付目标是 HTML。
- 只有用户要求 PowerPoint 时才把 `deck.pptx` 加入 delivery。
- 只有用户要求 PDF 时才把 `export.pdf` 加入 delivery。
- 后台产物必须记录 `deliver_to_user=false`。
- 未经用户要求，不把提示词、专家中间意见或调试文件作为最终交付物。

## 续跑规则

当用户说“继续”“重做第 N 页”或“用上一次结果”时：

1. 加载 `artifact_index.json`。
2. 找到请求范围内最新 active 产物。
3. 仅重算 stale 依赖。
4. 写入新版本 manifest。
5. 除非 retention policy 要求清理，否则保留旧产物用于审计。
