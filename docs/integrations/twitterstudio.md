# TwitterStudio Integration Contract

VDG is a local, brand-isolated subsystem of TwitterStudio. It produces a
validated English renderer prompt / Decision Card for manual ChatGPT Images;
it never publishes, controls n8n, or automates ChatGPT.

The TwitterStudio session entry for this contour is
[Navigator VDG](../../../TwitterStudio/docs/features/navigator-visual-decision-generator.md). Read it
before changing the boundary, then read this repository's `AGENTS.md`,
`PRD.md`, `README.md`, and `progress.md`.

## External final-post path

`nvc mysql-worker` claims only
`twitter_posting_studio.content_final_posts.external_text_prompt_status =
'PENDING'`, reads `final_text` and `globalbd_id`, and writes only the matching
`external_text_prompt_*` fields. n8n wf7/wf8 retains ownership of replies,
Telegram package delivery, and publication. The controlling TwitterStudio
contract is `docs/archive/external-text-prompt-agent-contract.md`.

Ordinary rows have both `visual_integration_mode` and `visual_project_id` set
to `NULL`. Sponsored final-post handling requires a controlled project ID;
VDG never infers sponsor identity from text.

## Manual control-chat path

`Create → Generate Prompt` in the local orchestrator writes only
`twitter_posting_studio.manual_visual_prompt_requests`. The scheduled command
below resolves its local profile by `globalbd_id` and writes only the prompt
and status to that table:

```text
nvc.exe manual-prompt-worker --poll-seconds 15 --batch-size 10
```

The control bot delivers a `READY` manual row directly to the final-post chat.
This route must never create a signal, draft, `content_final_posts` row, n8n
event, or Zenno queue row. A delivery retry reuses the existing validated
prompt; it must not invoke Codex again.

For `ORGANIC`, `visual_project_id` is absent. `SPONSORED` and
`SPONSORED_SERIES` require it and resolve only the matching local project pack.

## Security and local data

Brand profiles, reference assets, ChatGPT Project instructions, project packs,
run traces, post text, generated cards, and `.env` remain local and ignored by
Git. `globalbd_id` is the sole cross-system brand key; no assets, registries,
or series history may cross that boundary.
