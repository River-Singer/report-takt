任务：生成 `repair_instruction.json` 或 `json_patch.json`。

输入：
- validation report
- verifier report
- affected artifacts
- user feedback

规则：
- 只修复最小受影响范围。
- 保留有来源支撑的内容。
- 更新 artifact 依赖关系和版本。
- 除非依赖确实变更，不触发全 deck 重跑。
- P0 问题必须指向具体原子 skill：模板分析、页面 brief、配图、组件拼装、图表、视觉一致性或最终 JSON。

只输出 JSON。
