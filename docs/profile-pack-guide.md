# Brand Profile Pack Guide

## Purpose

Every `global_brand_id` is an isolated local profile. It is the only source of
brand-specific identity, visual policy, canonical reference files, project packs
and ChatGPT Project Instructions for a VDG request.

Git does not mirror real profiles. It contains only `profiles/_template/` so
that profile setup remains consistent without publishing rules or assets.

## Add a profile

1. Copy `profiles/_template/` to `profiles/<GLOBAL_BRAND_ID>/`.
2. Set `global_brand_id` and `chatgpt_project_name` in `profile.yaml`.
3. Create all required registries and scene-module files.
4. Put canonical reference files in `canonical-assets/` and register their
   authority scopes and constraints.
5. Write the concise `chatgpt-project-instructions.md` used in ChatGPT Project
   Settings → Instructions.
6. Add optional sponsored project packs under `projects/<PROJECT_ID>/` with
   `project-brief.yaml` and `asset-index.yaml` (JSON alternatives are accepted).
7. Run profile validation before compiling a post.

## Isolation guarantees

- VDG refuses a missing or unknown `global_brand_id`.
- A project pack must belong to the active profile.
- Asset selection never searches other profiles.
- Series history, ChatGPT Project names, and source-authority traces are scoped
  to the active profile and project only.

## Project pack contract

`project-brief` is validated against the source 2.0.0 contract: it controls
fit, visual bridge, weight across four channels, format, continuity locks and
approved claim sources. `asset-index` uses the source 1.0.0 fields:
`asset_id`, `asset_type`, `source_of_truth`, `allowed_uses` and optional
preservation limits. No absent logo, UI, mascot, claim or metric is invented.

The runtime creates an upload manifest from the canonical brand asset plus only
the selected helper/project/rendering assets, always at most three files.
For a helper, declare a `helper_assets` mapping in `profile.yaml` from its
registry ID to a dedicated `canonical_assets` item. Include `prompt_reference`
on every active canonical asset: VDG will embed the actual filename and this
short authority description in the final renderer prompt.
