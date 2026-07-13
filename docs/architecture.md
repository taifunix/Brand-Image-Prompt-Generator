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

The only planned production data boundary is MySQL. VDG does not call n8n,
Telegram, or X. n8n owns delivery and publication orchestration.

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
