# Navigator Visual Decision Generator

VDG is the local visual-decision compiler used by TwitterStudio. It turns a
publication-ready post into a validated English **Decision Card**: an exact
manual prompt and upload manifest for the appropriate ChatGPT Images Project.
It does not generate or publish images itself.

For cross-system ownership, control-chat delivery, and MySQL boundaries, see
the parent feature contract at
`C:\Users\Vibecoder\!MyProjects\TwitterStudio\docs\features\navigator-visual-decision-generator.md`.

## Concept diversity

Concept Director uses Verbalized Sampling at the candidate stage: it models a
distribution of plausible visual concept families and selects exactly three
different families before deterministic gates and scoring. A railway switch,
tracks, route fork, or manual lever is prohibited unless the post was
classified with the `ROUTE` visual grammar; it is never a default explanation
metaphor.

## Local launch

Requires Python 3.12+ and an authenticated `codex` CLI for production runs.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
Copy-Item profiles\_template profiles\MY_BRAND -Recurse
# Fill the local, ignored profiles\MY_BRAND\ profile and its assets.
.\.venv\Scripts\nvc.exe validate-profile --brand MY_BRAND
.\.venv\Scripts\nvc.exe compile --brand MY_BRAND --post-file input\post.txt --output output\decision-card.md
```

For deterministic development/testing without Codex, set `VDG_FIXTURE_LLM=1`.

## MVP file contract

- Input: `input/post.txt` (or any `--post-file`). Put `[SPONSORED]` or
  `[SPONSORED_SERIES]` and `Project: Name` in the post when applicable.
- Output: `output/decision-card.md` (or `--output`).
- Trace: an ignored `runs/<run-id>/trace.json` with route, analysis,
  candidates, scoring choice, frozen decision, manifest and Card QA.

For sponsored posts a valid local pack is mandatory:

```powershell
.\.venv\Scripts\nvc.exe compile --brand MY_BRAND --project SLEEPAGOTCHI --post-file input\post.txt --output output\decision-card.md
```

`--project` and `Project:` must agree. Sponsored posts must identify a project.

## Manual ChatGPT Images workflow

1. Create a ChatGPT Project per brand, plus separate Projects for recurring
   sponsored series. Copy that profile's local Project Instructions into its
   Settings → Instructions.
2. Open the Project named by the Decision Card.
3. Upload the profile's permanent reference set once to Project Sources. Use
   the exact local `project_source_assets` list for that brand; the Navigator
   profile currently includes its canonical sheets and dedicated helper sheets.
4. Treat the Decision Card's **Active Project Sources** list as the small,
   render-critical subset of those already uploaded files; do not re-upload
   them for every run.
5. Paste the English prompt unchanged and generate manually.
6. Judge the image as operator and record calibration feedback:

```powershell
.\.venv\Scripts\nvc.exe record-feedback --run runs\<run-id> --verdict IMAGE_ACCEPTED --note "ready"
```

For an accepted sponsored-series image, add `--series-state
profiles\MY_BRAND\projects\PROJECT\series-state.json`; only accepted output
updates continuity history. `IMAGE_REJECTED` is retained as feedback only in
this MVP.

## Other commands

```powershell
# Local image edit: frozen domains cannot be changed.
.\.venv\Scripts\nvc.exe compile-edit --source-image image.png --change "remove small glare" --preserve composition --output output\edit-packet.json

# Test suite
.\.venv\Scripts\python -m pytest --basetemp .pytest-tmp-local -p no:cacheprovider -q
```

## TwitterStudio MySQL worker

VDG claims only `external_text_prompt_status = 'PENDING'` rows and writes only
the approved external-prompt fields. Copy `.env.example` to the ignored `.env`,
set the dedicated MySQL worker credentials, then test one polling pass:

```powershell
.\.venv\Scripts\nvc.exe mysql-worker --once
```

Run continuously after the one-shot check succeeds:

```powershell
.\.venv\Scripts\nvc.exe mysql-worker --poll-seconds 15 --batch-size 10
```

The worker maps `globalbd_id` directly to the isolated local VDG brand profile:
the profile directory and its `global_brand_id` must use the canonical database
identifier (for example, Navigator is `1502`; Explorer is reserved as `2`).
`display_name` remains the human-readable brand name. For an organic post,
`visual_integration_mode` and `visual_project_id` are both
`NULL`. Sponsored rows require both fields. It writes a plain English renderer
prompt to `external_text_prompt`; detailed Decision Cards and traces remain
local under `runs/`. Each generation attempt has a fifteen-minute budget across
all Codex stages. VDG makes at most three attempts per explicitly requested job:
the initial attempt plus two retries. After all attempts fail or time out, the
job is written as `ERROR`. A live retry refreshes its `PROCESSING` heartbeat;
a `PROCESSING` job older than fifteen minutes is marked `ERROR`.

See [docs/architecture.md](docs/architecture.md),
[docs/profile-pack-guide.md](docs/profile-pack-guide.md),
[docs/provider-adapter-guide.md](docs/provider-adapter-guide.md),
[docs/qa-and-repair-guide.md](docs/qa-and-repair-guide.md), and
[docs/testing-guide.md](docs/testing-guide.md).

## Manual control-chat worker

`Create → Generate Prompt` in the TwitterStudio control bot writes an isolated
manual request; it cannot create a post or publication event. Its separate
worker compiles the prompt and the control bot sends the original post plus the
prompt to the final-post chat:

```powershell
.\.venv\Scripts\nvc.exe manual-prompt-worker --once
.\.venv\Scripts\nvc.exe manual-prompt-worker --poll-seconds 15 --batch-size 10
```

The persistent Task Scheduler task is `TwitterStudio VDG Manual Prompt Worker`.
It uses the same executable and start directory as the external worker, with
arguments `manual-prompt-worker --poll-seconds 15 --batch-size 10`. See
[docs/integrations/twitterstudio.md](docs/integrations/twitterstudio.md) for
the two isolated data contracts.
