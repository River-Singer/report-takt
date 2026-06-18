任务：生成 `management_message_ir.json`。

把弱标题、原文小标题和松散摘要改写成管理层可读的信息：
- 结论
- 行动
- 风险
- 取舍
- 决策请求

正文信息优先使用“判断 + 证据 + 建议”。标题类型应明确为 conclusion、action、decision、evidence 或 risk。

规则：
- 不得编造事实。
- 每条信息必须绑定 `evidence_refs`。
- 标题优先使用 1 行，最多 2 行。
- 避免“背景介绍”“情况说明”“方案概述”这类弱标题。
- 可优先采用“应对 X，需要 Y”“建议采用 X，以实现 Y”“第一阶段应以 X 起步，控制 Y 风险”等结论化句式，但不得机械套用。
- 区分 `internal_fact`、`external_fact`、`inference`、`recommendation`；建议和推论不得伪装为事实。

只输出 JSON。
