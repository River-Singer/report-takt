# 中间产物契约

当任务需要中间状态、续跑、云端执行或本地调试时使用本契约。

## 必需 Manifest

- `artifact_manifest.json`：单次运行内的 append-only 产物索引。
- `artifact_index.json`：按逻辑路径、slide id、skill id 查询最新产物。
- `render_cache_manifest.json`：记录渲染产物及是否交付给用户。

## 产物字段

每个产物条目必须包含：

- `artifact_id`: stable ID such as `art-slide-003-brief-v2`.
- `logical_path`: path-like name such as `agent_workspace/slide_briefs/slide-003.json`.
- `artifact_type`: schema or semantic type.
- `version`: integer version.
- `content_hash`: hash of content after redaction.
- `uri`: local path or remote object URI.
- `created_by`: atomic skill or renderer.
- `depends_on`: artifact IDs that affect this artifact.
- `status`: `active`, `stale`, `superseded`, or `failed`.
- `visibility`: `internal`, `debug`, or `delivery`.
- `delivery`: boolean.

## 复用规则

- 仅当依赖和源文件 hash 匹配时复用产物。
- 用户只修改一页时，只使该页及其下游 final JSON 失效，不重跑无关页面。
- 源文件变化时，使受影响的 evidence、brief、composition 和 final JSON 失效。
- `internal` 产物默认不作为用户交付物，除非用户明确要求调试。
- Codex 生成配图必须作为 `visual_asset` 或 `generated_image` 产物登记，并记录 prompt、slot、来源 slide 和复用限制。
