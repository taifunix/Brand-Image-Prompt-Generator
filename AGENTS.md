# Navigator Visual Decision Generator — Repository Guidance

## Purpose

This repository contains the Navigator Visual Decision Generator (VDG), a
deterministic visual-decision subsystem for TwitterStudio. It turns an approved
post into a validated English Decision Card for manual use in ChatGPT Images.
VDG does not publish to Telegram or X.

TwitterStudio is the parent system at
`C:\Users\Vibecoder\!MyProjects\TwitterStudio`. When a task changes the
cross-system contract, control bot, final-post path, n8n, or publication
boundary, also read its `Agents.md`, `PRD.md`, `README.md`, `progress.md`, and
the Navigator VDG feature document linked from its feature index.

## Context loading

Read these root documents before working on the system:

- `PRD.md` — product boundary and requirements.
- `README.md` — repository map and local workflow.
- `progress.md` — current implementation status and next milestone.

Load feature-specific context only when it is relevant:

- `docs/architecture.md` for module boundaries and the live MySQL workers.
- `docs/pipeline.md` for the runtime flow and state model.
- `docs/decision-card.md` for manual ChatGPT Images handoff.
- `docs/integrations/twitterstudio.md` for upstream/downstream contracts.
- `docs/superpowers/specs/` for approved designs.
- `docs/superpowers/plans/` for approved implementation plans.

## Non-negotiable product rules

- Keep the source specification under `Navigator_Visual_Compiler/` intact. Do not silently
  rewrite its schemas, weights, hard gates, or source-authority rules.
- Extend incomplete source schemas through runtime envelopes; do not alter the
  source contract to add runtime-only fields.
- Scope every runtime operation by `global_brand_id`; no registries, assets,
  project packs, ChatGPT Project instructions, or series histories may cross
  brand boundaries.
- Keep real brand profiles, project-specific rules, and reference assets local.
  Git tracks only the generic profile template and profile-validation contracts.
- Use Codex CLI only for semantic analysis, concept generation, and independent
  Decision Card review. Gates, scoring, freeze, asset limits, and schema checks
  must be deterministic code.
- Emit exactly three concept candidates before filtering. Never choose the best
  of invalid candidates.
- A Decision Card must be validated before it is written to the external sink.
- The manual renderer is ChatGPT Images. VDG emits instructions and an upload
  manifest; it does not automate ChatGPT, Telegram, n8n, or X.
- Human feedback on generated images is calibration data in the MVP. Do not
  automatically modify a profile, regenerate a card, or change rules from it.

## Engineering rules

- Use Python 3.12+, typed Pydantic contracts, `jsonschema`, PyYAML, Typer, and
  pytest unless an approved plan explicitly changes this.
- Every Git commit message must be written in clear, human-readable English and
  state the substantive content of the commit.
- Keep adapters replaceable: file adapters remain for local compilation;
  MySQL adapters are live production boundaries.
- Preserve an auditable trace with source/rule provenance, never secrets.
- Treat `runs/`, local input/output, credentials, generated images, unpublished
  post text, real profile packs, and reference assets as local data. They must
  remain ignored by Git.
- Use `apply_patch` for file edits. Do not reset, discard, or rewrite unrelated
  user changes.
- Validate profile YAML and all JSON outputs before advancing the pipeline.

## Documentation maintenance

Treat documentation as part of every retained behavior, contract, operational,
or workflow change. Update the closest owning document under `docs/`, then
update `README.md` when contour status changes and `progress.md` with the
current handoff or unresolved operational risk. Do not add a changelog for
routine inspection or failed experiments.

When a VDG change affects a TwitterStudio-owned database contract, control bot,
final-post path, n8n workflow, Scheduler operation, or publication boundary,
also update the owning TwitterStudio feature document, its `README.md` and
`progress.md` when required by `TwitterStudio/Agents.md`, and its backlog when
an unresolved item changes. Conversely, do not document unrelated TwitterStudio
work in this repository.

## Verification

When implementation exists, run the smallest relevant test set first, then the
full suite before reporting completion. Do not claim passing tests without
recording their command and result in `progress.md`.
