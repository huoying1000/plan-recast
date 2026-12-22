# 方案复核 · 预览版尚未生成

以文末的 JSON 为唯一记录。用实际数据替换示例值，事实变化时据此更新下表。
交给检查器时，可单独提交 JSON，也可用 UTF-8 编码的 Markdown 文件，其中只保留一个 JSON 代码块。

| 决定 | 交付状态 | 实际效果 | 待补证据 | 下一步负责人 |
| --- | --- | --- | --- | --- |
| 暂缓导出 | 未做 | 未知 | 在未登录状态下尝试打开预览副本，记录结果 | 编辑 |

示例中的输入指纹是对 `brief` 这 5 个 UTF-8 字节计算的 SHA-256 摘要。
预览版尚未生成，导出继续暂缓。计划通过结构检查时，实际效果仍可能未知。

```json
{
  "schema_version": "1.0",
  "scope": {
    "revision": "draft-b",
    "run": "review-b",
    "started_at": "2025-01-01T00:00:00Z",
    "input_sha256": "29a8825bd242f14386ee528d76e0e8f1e38f3c8c4047d7b2d6df7493368a17d0",
    "artifact_sha256": null
  },
  "promises": [
    {
      "id": "read",
      "subject": "A reader can open the preview without an account.",
      "delivery": "open",
      "delivered_by": null,
      "effect": "unknown",
      "measured_by": null
    }
  ],
  "evidence": [
    {
      "id": "gap",
      "kind": "missing",
      "source": null,
      "revision": "draft-b",
      "run": "review-b",
      "input_sha256": "29a8825bd242f14386ee528d76e0e8f1e38f3c8c4047d7b2d6df7493368a17d0",
      "artifact_sha256": null,
      "observed_at": null,
      "valid_until": null,
      "owner": "editor"
    }
  ],
  "gates": {
    "G01": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G02": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G03": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G04": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G05": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G06": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G07": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G08": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G09": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G10": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G11": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G12": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G13": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."},
    "G14": {"status":"unknown","level":"guidance","proof":"gap","owner":"editor","reason":"No preview built."}
  },
  "actions": [
    {
      "id": "export",
      "verb": "publish",
      "object": "preview copy",
      "revision": "draft-b",
      "owner": "editor",
      "requires": [
        "G03",
        "G07",
        "G09",
        "G14"
      ],
      "authority_ref": null,
      "expires_at": null,
      "digest": null,
      "state": "hold"
    }
  ]
}
```
