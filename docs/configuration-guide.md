# Configuration Guide

Tracked configuration is limited to package defaults and generic templates.
Local profile packs, asset paths, ChatGPT Project Instructions and all provider
credentials are ignored by Git.

`profile.yaml` must have an uppercase `global_brand_id`, `display_name`,
`chatgpt_project_name`, and at least one `canonical_assets` record for actual
compilation. The first asset is the mandatory canonical brand reference. Each
subsequent render may use only two additional approved assets.

Use environment variables only for ephemeral local provider selection; do not
place keys in repository files. `VDG_FIXTURE_LLM=1` is testing-only.
