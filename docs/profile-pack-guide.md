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
6. Add optional sponsored project packs under `projects/<PROJECT_ID>/`.
7. Run profile validation before compiling a post.

## Isolation guarantees

- VDG refuses a missing or unknown `global_brand_id`.
- A project pack must belong to the active profile.
- Asset selection never searches other profiles.
- Series history, ChatGPT Project names, and source-authority traces are scoped
  to the active profile and project only.
