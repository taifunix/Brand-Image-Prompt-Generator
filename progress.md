# Progress

## Current milestone

**Status:** file-backed CLI and MySQL workers are live. The control-chat
manual VDG route has completed an end-to-end delivery to the final-post chat.

## Confirmed decisions

- VDG is a subsystem of TwitterStudio, not an independent publishing product.
- MVP uses `input/post.txt` and `output/decision-card.md` as the only external
  file contract.
- `global_brand_id` is the canonical TwitterStudio database identifier and a
  required CLI argument; `project_id` is optional. Navigator is `1502` and
  Explorer is reserved as `2`.
- Every brand has fully isolated canonical assets, registries, packs, history,
  and ChatGPT Project instructions.
- Codex CLI is the initial LLM adapter for analysis, concepts, and independent
  Decision Card review.
- ChatGPT Images is a manual renderer. The final MVP output is an English
  Decision Card plus a precise upload manifest.
- Final-post prompts use MySQL with n8n delivery; manual VDG prompts use an
  isolated MySQL table and direct control-bot delivery to the final-post chat.
- Decision Card QA is automated before handoff; image acceptance/rejection is
  manual calibration feedback in MVP.
- Automatic recovery from `IMAGE_REJECTED` is a future feature, not MVP.
- Git stores only generic VDG code, templates, contracts, and documentation.
  Real brand profiles, project-specific rules, and reference assets are local.

## Completed discovery

- Read every Markdown, YAML, and JSON file in the supplied source package.
- Inspected all eight supplied visual reference images.
- Identified source-schema gaps that require runtime envelopes rather than
  source-schema edits.
- Confirmed that ChatGPT subscription image generation is manual; API use is a
  separate billing surface. ChatGPT Projects can retain files and instructions,
  but do not replace the Decision Card contract.

## Implemented MVP

- File input/output, run trace, request router and profile isolation.
- Codex CLI adapter plus fixture adapter for deterministic tests.
- Exactly-three candidate flow, hard gates, weighted score and full tie-break.
- Decision freeze, max-three asset manifest, sponsored project packs and
  accepted-only series-state updates.
- English Decision Card, independent Card review, deterministic Card QA,
  IMAGE_EDIT packet and manual image feedback records.
- Dedicated helper-reference mapping: a selected helper resolves to its own
  canonical asset, and the render prompt names the exact active filename.
- Frozen framing modes: `WHOLE_FIGURE_SAFE` supports any complete natural pose
  without edge cropping; `WAIST_UP_SAFE` is the only allowed crop.
- Every Codex CLI stage is ephemeral and receives its own disposable working
  directory; no previous post or CLI session is resumed across pipeline runs.
- MySQL worker has a fifteen-minute budget per generation attempt and makes at
  most three attempts (initial plus two retries) before writing `ERROR`. A
  retry refreshes the `PROCESSING` heartbeat. Its MySQL connection uses
  autocommit so every poll sees newly queued `PENDING` rows.
- Concept Director uses Verbalized Sampling inside its existing candidate call:
  candidates must declare distinct concept families, and route-switch imagery
  is rejected unless semantic analysis selected the ROUTE grammar.
- JSON Schema validation for project briefs/indexes and 34 automated tests.

## Deferred to TwitterStudio integration

- n8n/Telegram delivery for final-post prompts remains owned by TwitterStudio;
  VDG writes only contracted MySQL fields. The separate manual VDG route is
  delivered by the TwitterStudio control bot and never enters n8n.
- Automated image inspection or automatic reaction to IMAGE_REJECTED.
- Direct Image API provider; ChatGPT Images remains a manual handoff.

## Reference-asset preparation roadmap

The following local, brand-specific reference work is deliberately separate
from the VDG runtime and must not be committed with the real source images:

1. **Scene reference normalization — next.** Split
   `06_SOFT_C2_HONEST_REVIEW.png` into
   `HYPE_VS_USEFUL_SCENE_REFERENCE.png` and
   `HONEST_REVIEW_SCENE_REFERENCE.png`.
2. Split `07_COZY_COMMUNITY_SPONSORED.png` into
   `COZY_LOOP_SCENE_REFERENCE.png`,
   `COMMUNITY_PULSE_SCENE_REFERENCE.png`, and
   `SPONSORED_PROJECT_INTEGRATION_REFERENCE.png`.
3. After the five files exist, register each as a module-specific optional
   reference. They must be selected only for the matching scene module and
   never all be active for one render.
4. Keep `01`, `04`, and `08` intact. Consider focused derivatives of
   `02_NAVIGATOR_BODY_LANGUAGE.png` only if repeated production renders show
   pose drift.

## MySQL worker operations roadmap

1. The `TwitterStudio VDG MySQL Worker` task runs
   `nvc.exe mysql-worker --poll-seconds 15 --batch-size 10` from the repository
   root. Configure Task Scheduler to refuse a second concurrent instance and
   restart after failure.
2. The `TwitterStudio VDG Manual Prompt Worker` task runs
   `nvc.exe manual-prompt-worker --poll-seconds 15 --batch-size 10` from the
   same directory. The control bot must retain send permission in the final
   post chat so it can deliver `READY` rows.
3. A failed `ERROR` job is deliberately never retried by the worker. Correct
   its cause first, then intentionally create or requeue a fresh `PENDING`
   request when a new Codex generation is authorised.

## Verification

Run the verification command in README; use a fresh `--basetemp` directory in
this restricted Windows environment.

Latest verification: `python -m pytest --basetemp .pytest-tmp-fifteen-minute-final -p
no:cacheprovider -q` — **43 passed** (2026-07-14).
