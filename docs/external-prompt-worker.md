# External Prompt Worker

## Purpose and boundary

`nvc mysql-worker` is the production input/output adapter between TwitterStudio
and VDG. It receives an approved publication-ready post from MySQL, compiles a
validated plain-English renderer prompt, and writes that prompt back to the
same row. It does not call n8n, Telegram, X, or ChatGPT Images.

The worker owns only the external-prompt fields in
`twitter_posting_studio.content_final_posts`. It must never change `final_text`,
the main post status, publication state, replies, or Zenno fields.

## Database contract

The worker reads `id`, `final_text`, `globalbd_id`,
`visual_integration_mode`, and `visual_project_id`.

It writes only `external_text_prompt`, `external_text_prompt_status`,
`external_text_prompt_requested_at`, `external_text_prompt_ready_at`,
`external_text_prompt_error`, and `updated_at`.

Navigator currently uses canonical brand ID `1502`; Explorer is reserved as
`2`. A local profile directory and its `global_brand_id` must match the
database identifier exactly.

## Queue state and retry policy

```text
PENDING -> PROCESSING -> READY
                     -> ERROR
```

The worker atomically claims a `PENDING` row so another worker cannot claim it
again. `READY` stores the plain renderer prompt; `ERROR` stores a short,
secret-free diagnostic. A `PROCESSING` row without a refreshed heartbeat for
15 minutes is failed as stale when a worker starts.

One explicitly queued job has at most three generation attempts: the initial
attempt plus two retries. Each attempt has a 15-minute deadline and refreshes
the heartbeat before it begins. Existing `ERROR` rows are never silently
requeued; requeueing is an explicit operator action.

## Local run and verification

Copy `.env.example` to the ignored `.env` and set only local MySQL credentials.
Do not commit `.env`, database exports, generated prompts, traces, profiles, or
reference assets.

```powershell
# One polling pass, then exit.
.\.venv\Scripts\nvc.exe mysql-worker --once

# Continuous foreground diagnostic session.
.\.venv\Scripts\nvc.exe mysql-worker --poll-seconds 15 --batch-size 10
```

The production polling cadence is 15 seconds. A batch is processed
sequentially, so one worker does not run multiple Codex generations at once.

## Windows Task Scheduler

The persistent task is `TwitterStudio VDG MySQL Worker`:

```text
Program/script: C:\Users\Vibecoder\!MyProjects\TwitterImage\.venv\Scripts\nvc.exe
Arguments: mysql-worker --poll-seconds 15 --batch-size 10
Start in: C:\Users\Vibecoder\!MyProjects\TwitterImage
```

For persistent operation, configure it to run as `Vibecoder` **whether or not
the user is logged on**, storing the Windows password in Task Scheduler. Keep
`MultipleInstancesPolicy = IgnoreNew` and restart after failure every one
minute for five attempts. Do not run it as `SYSTEM`: it cannot use the
authenticated Codex CLI profile of `Vibecoder`.

`InteractiveToken` / “run only when user is logged on” is insufficient: the
worker stops with the user session and valid jobs remain `PENDING`.

## Operational checks

```powershell
schtasks.exe /Query /TN "TwitterStudio VDG MySQL Worker" /FO LIST /V
```

Expected steady state: `Status: Running`. If it is `Ready` while rows are
`PENDING`, start it once:

```powershell
schtasks.exe /Run /TN "TwitterStudio VDG MySQL Worker"
```

A newly queued post should become `PROCESSING` within the polling interval,
then `READY` or `ERROR`. Do not edit unrelated post or publication fields to
recover a job.

## Verified state

Live MySQL integration has been verified with Navigator (`globalbd_id = 1502`):
the worker has claimed `PENDING` rows and written `READY` renderer prompts.
The remaining operational requirement is persistence across logout/reboot via
the non-interactive Task Scheduler configuration above.

## Separate manual prompt worker

The control-chat `Generate Prompt` route is deliberately not part of this
final-post worker. `nvc manual-prompt-worker` uses only
`manual_visual_prompt_requests`; it writes a Decision Card's extracted prompt
and never touches `content_final_posts`. The control bot, not n8n, delivers
that completed prompt to the final-post chat. Its Scheduler task is
`TwitterStudio VDG Manual Prompt Worker` with arguments
`manual-prompt-worker --poll-seconds 15 --batch-size 10`.

See [TwitterStudio integration](integrations/twitterstudio.md) for the
non-overlap guarantee and the manual request state machine.
