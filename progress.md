# Progress

## Current milestone

**Status:** design approved; documentation baseline prepared; awaiting review
of the written design before implementation planning.

## Confirmed decisions

- VDG is a subsystem of TwitterStudio, not an independent publishing product.
- MVP uses `input/post.txt` and `output/decision-card.md` as the only external
  file contract.
- `global_brand_id` is a required CLI argument; `project_id` is optional.
- Every brand has fully isolated canonical assets, registries, packs, history,
  and ChatGPT Project instructions.
- Codex CLI is the initial LLM adapter for analysis, concepts, and independent
  Decision Card review.
- ChatGPT Images is a manual renderer. The final MVP output is an English
  Decision Card plus a precise upload manifest.
- n8n sends Decision Cards to Telegram. Production I/O will be MySQL-based.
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

## Next milestone

1. User reviews the written design specification.
2. Write an implementation plan.
3. Build the Python package, file adapters, NAVIGATOR profile, CLI, tests, and
   documentation.

## Verification

No runtime code or automated tests exist yet.
