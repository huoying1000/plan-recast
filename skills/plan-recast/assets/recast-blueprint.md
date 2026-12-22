# Recast review · an unbuilt preview

The JSON below is the only record. Replace the synthetic values and re-render this short view when facts change. Save as UTF-8 Markdown with exactly one fenced JSON block, or give the checker the JSON alone.

| Decision | Delivery | Effect | Evidence needed | Next owner |
| --- | --- | --- | --- | --- |
| Hold the export | Open | Unknown | Try the signed-out path on a review copy | Editor |

The input digest here is SHA-256 of the five UTF-8 bytes in `brief`. No artifact exists yet. Keep the action on hold. A structurally valid plan may have no measured outcomes.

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
