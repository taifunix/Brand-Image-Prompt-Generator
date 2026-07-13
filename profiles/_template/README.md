# Local Brand Profile Template

Copy this directory to `profiles/<GLOBAL_BRAND_ID>/` and keep the copied folder
local. The real profile is intentionally excluded from Git because it contains
brand-specific rules and canonical reference assets.

## Required profile contents

```text
profiles/<GLOBAL_BRAND_ID>/
  profile.yaml
  registries/
    identity.yaml
    body-language.yaml
    helpers.yaml
    rendering.yaml
    text-policy.yaml
    composition.yaml
  scene-modules/
  canonical-assets/
  chatgpt-project-instructions.md
  projects/<PROJECT_ID>/
    project-brief.yaml
    asset-index.yaml
    series-state.yaml
    assets/
```

## Setup rules

1. Use an uppercase underscore identifier for `GLOBAL_BRAND_ID`.
2. Fill all canonical registries before any compile run.
3. Register every reference asset with a role, authority scope, source path,
   preservation requirements, and adaptation limits.
4. Keep only approved project facts and assets in a project pack.
5. Validate the profile before use with `nvc validate-profile --brand <ID>` once
   the CLI is implemented.
6. Create the matching ChatGPT Project manually and paste the local
   `chatgpt-project-instructions.md` into Settings → Instructions.
