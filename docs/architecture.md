# Architecture

VDG runs locally on the Windows Server that hosts Codex CLI. Its decision core
is provider-neutral and brand-scoped by `global_brand_id`; only the Codex CLI
semantic stages are non-deterministic. Gates, scoring, freeze, asset limits,
schema checks, and handoff compilation are deterministic code.

```text
file CLI ────────────────────────────────────────────────> Decision Card file
content_final_posts ─> mysql-worker ─> external prompt ─> n8n final package
control-chat request ─> manual-prompt-worker ─> prompt ─> control bot final chat
```

VDG itself does not call Telegram, n8n, X, or ChatGPT Images. It produces the
validated renderer decision; TwitterStudio owns transport and publication.

## Production adapters

`mysql-worker` owns only `content_final_posts.external_text_prompt_*`. It
atomically claims `PENDING`, compiles a plain English prompt, and writes `READY`
or a safe `ERROR`. It never changes final text, replies, publication status, or
Zenno state. n8n owns that path after `READY`.

`manual-prompt-worker` owns only `manual_visual_prompt_requests`. It receives
control-chat-created `PENDING` rows and writes the renderer prompt plus state.
The TwitterStudio control bot delivers `READY` rows and marks them `DELIVERED`.
This path must never create a post, draft, n8n event, or publication-queue row.

Both workers use a conditional claim and `claim_token` where the table supports
it. A Codex run may outlive MySQL's idle timeout, so the worker reconnects
before persisting a final state. A job has a fifteen-minute attempt budget and
at most three generation attempts; an old `PROCESSING` row becomes `ERROR`.

## Layers

- **contracts:** Pydantic runtime models, source JSON Schema validation, and
  extension envelopes.
- **profiles:** `global_brand_id` isolation, assets, registries, project packs,
  and series history. Real packs are local; Git ships `profiles/_template`.
- **core:** routing, authority resolution, gates, scoring, freezing, asset
  resolution, and compilation.
- **adapters:** file, Codex CLI, final-post MySQL, and manual-request MySQL.
- **handoff:** Decision Card and ChatGPT Project instruction compilation.
- **feedback:** manual operator calibration records only.

## Source compatibility

The supplied schemas remain intact under `specification/`. Runtime-only data
lives in typed envelopes around original-schema-valid payloads, preserving the
source contract while retaining an auditable local trace.
