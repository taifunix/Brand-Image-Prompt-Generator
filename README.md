# Navigator Visual Decision Generator

Navigator Visual Decision Generator (VDG) is the visual-decision component of
TwitterStudio. It produces a validated English Decision Card for a human
operator to paste into the correct ChatGPT Images Project with the exact
reference files required for that render.

## Current status

The product design is approved and documented. Runtime implementation has not
started yet. See [progress.md](progress.md) for the active milestone and
[docs/superpowers/specs/2026-07-13-navigator-visual-decision-generator-design.md](docs/superpowers/specs/2026-07-13-navigator-visual-decision-generator-design.md)
for the approved design.

## Repository map

```text
AGENTS.md                         durable repository rules
PRD.md                            product boundary
progress.md                       current work status
Navigator_Visual_Compiler/         immutable source package
Reference Images/                 supplied Navigator visual references
profiles/                         isolated multi-brand profile packs
docs/                             architecture, integration, and feature docs
input/post.txt                    ignored local MVP input
output/decision-card.md           ignored local MVP output
runs/                             ignored trace artifacts
```

## Planned MVP use

```powershell
nvc validate-profile --brand NAVIGATOR
nvc compile --brand NAVIGATOR --post-file input/post.txt --output output/decision-card.md
```

For a sponsored run:

```powershell
nvc compile --brand NAVIGATOR --project SLEEPAGOTCHI --post-file input/post.txt --debug
```

The CLI and its dependencies will be added after the approved implementation
plan is reviewed.

## ChatGPT Images handoff

Create one ChatGPT Project per global brand and a separate Project for each
recurring sponsored series. Put the generated profile instructions in the
Project's Settings → Instructions field. The Decision Card names the target
Project and lists only the files to upload for that run.

Project memory is helpful context, not a deterministic contract: the Decision
Card always repeats the essential locked decision and upload list.

## Security and local data

Do not commit API keys, credentials, unpublished posts, run traces, generated
images, operator feedback, real brand profile packs, project-specific rules, or
private partner assets. See
[docs/security-and-gitignore.md](docs/security-and-gitignore.md).

## Adding a new brand profile

Copy `profiles/_template/` to a new local directory named with the target
`GLOBAL_BRAND_ID`. Fill its profile metadata, registries, canonical assets,
ChatGPT Project instructions, and optional project packs. The real profile is
deliberately ignored by Git; the template and its validation contract are not.
See [docs/profile-pack-guide.md](docs/profile-pack-guide.md).
