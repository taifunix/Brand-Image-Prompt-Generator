# Architecture

VDG runs as a local Python worker on the Windows Server that already hosts
Codex CLI for TwitterStudio. In MVP it is invoked manually through its CLI. In
production it will be invoked by a MySQL-backed job/source adapter.

```text
TwitterStudio final_post
  -> VDG input adapter
  -> profile-scoped decision pipeline
  -> Decision Card sink
  -> existing n8n workflow
  -> Telegram operator
  -> manual ChatGPT Images render
```

The production data boundary is MySQL. VDG does not call n8n, Telegram, or X.
n8n owns delivery and publication orchestration.

## MySQL external-prompt worker

`nvc mysql-worker` implements the TwitterStudio external-text-prompt contract.
It polls a small batch of `PENDING` rows, atomically changes a row to
`PROCESSING`, re-reads that specific row, runs the normal VDG pipeline, and
writes one complete plain-English renderer prompt with `READY`. It only updates
`external_text_prompt`, `external_text_prompt_status`,
`external_text_prompt_ready_at`, `external_text_prompt_error`, and `updated_at`.
It never changes `final_text`, main post status, publication state, replies, or
the Zenno queue.

The job row's `globalbd_id` selects the local profile. `visual_integration_mode`
and `visual_project_id` are both NULL for organic jobs; sponsored jobs must
provide both. Each worker attempt has a fifteen-minute budget across the
complete Codex pipeline. A job makes at most three attempts (the first plus two
retries) before the worker writes `ERROR`; each retry refreshes the processing
heartbeat. It emits only a short safe error on a final failure or timeout, and
marks stale `PROCESSING` rows older than fifteen minutes as `ERROR` at startup.

## Layers

- **contracts:** Pydantic runtime models, original JSON Schema validation, and
  extension envelopes.
- **profiles:** loading and isolation of `global_brand_id` policy, assets, and
  project packs. Real packs are local; Git ships only `profiles/_template`.
- **core:** request routing, authority resolution, gates, scoring, freezing,
  asset resolution, and compilation.
- **adapters:** Codex CLI, file source/sink/store in MVP, and future MySQL
  implementations.
- **handoff:** Decision Card and ChatGPT Project instruction compilation.
- **feedback:** manual operator calibration records only.

## Source schema compatibility

The supplied schemas are preserved under `specification/`. Runtime-only fields
such as `visual_thesis`, asset paths, or extended series history live in typed
envelopes around an original-schema-valid payload. This preserves source
contracts and lets the trace expose implementation details safely.
