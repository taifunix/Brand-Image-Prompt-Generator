# Navigator Visual Decision Generator — Design

**Date:** 2026-07-13
**Status:** approved design, awaiting written-spec review
**Scope:** file-backed MVP for the TwitterStudio visual-decision subsystem

## 1. Outcome

Navigator Visual Decision Generator (VDG) transforms an approved post into one
validated English Decision Card for manual use in ChatGPT Images. It is a
multi-brand, deterministic visual-decision compiler, not an image renderer,
publisher, or web application.

The supplied Navigator Visual Compiler package under
`Navigator_Visual_Compiler/` is the authoritative product
source. Its schemas, weights, hard gates, Source Authority rules, and Conflict
Register are retained. Runtime gaps are handled by extension envelopes, never
by silently editing the supplied source schemas.

## 2. TwitterStudio boundary

TwitterStudio already generates ideas with Codex CLI on Windows, prepares final
posts through n8n workflows on Debian, stores operational data in MySQL, and
uses Telegram for control and delivery. VDG belongs on the Windows host beside
Codex CLI.

VDG does not integrate directly with Telegram, n8n, or X. In production it will
read `final_post` plus identifiers from MySQL, write the validated Decision Card
back to MySQL, and let existing n8n workflows deliver that field to the
operator.

The MVP reproduces only that storage boundary:

```text
input/post.txt -> nvc compile -> output/decision-card.md
```

The command receives `--brand <GLOBAL_BRAND_ID>` and optional `--project`. The
input file contains only the post text. Markers select integration mode.

## 3. Profile isolation

Every request requires a `global_brand_id`. A profile is self-contained and
does not inherit policy or assets from another profile. Each owns canonical
reference assets, brand registries, scene configuration, ChatGPT Project
Instructions, project packs, and series state.

```text
profiles/<GLOBAL_BRAND_ID>/
  profile.yaml
  registries/
  canonical-assets/
  projects/<PROJECT_ID>/
  chatgpt-project-instructions.md
```

Actual profile folders are local operational configuration and are excluded from
Git, as are their project-specific rules and reference assets. Git provides only
the `profiles/_template` skeleton and generic profile validation contracts, so a
new brand can be added consistently without leaking its policy or assets.

One ChatGPT Project is created for each global brand. Each recurring sponsored
series uses a separate ChatGPT Project with only the relevant profile locks and
approved series assets. The profile instructions are a compact, permanent
Renderer Capsule for the Project Settings → Instructions field.

## 4. Components

```text
nvc CLI
  -> FilePostSource
  -> ProfileLoader
  -> PipelineOrchestrator
       -> RequestRouter
       -> SourceAuthorityResolver
       -> CodexCliLlmAdapter
       -> SemanticAnalyzer
       -> ConceptDirector
       -> HardGateEvaluator
       -> ConceptScorer / TieBreaker
       -> DecisionFreezer
       -> AssetResolver
       -> DecisionCardCompiler
       -> DecisionCardReviewer
  -> FileRunStore
  -> FileDecisionSink
```

Codex CLI is restricted to three structured tasks: semantic analysis, exactly
three candidates, and an independent Decision Card review. Deterministic code
implements all gates, scoring, thresholds, tie-breaking, asset limits, freeze
invariants, and contract validation.

The future replacements are `MySQLPostSource`, `MySQLDecisionSink`, and
`MySQLRunStore`; they do not alter the core pipeline.

## 5. Runtime contracts

Original package JSON schemas stay unchanged. Typed runtime envelopes add the
fields needed for operation and audit:

- `RunContext`: run ID, brand, project, input source, timestamps.
- `AnalysisEnvelope`: source-schema-valid Analysis Record, visual thesis,
  authority-resolution trace, and classifier trace.
- `AssetManifestEnvelope`: source-schema-valid manifest plus source path, type,
  adaptation limits, and provenance.
- `SeriesStateEnvelope`: source-schema-valid state plus the additional history
  needed to prevent repetition.

Every runtime artifact records system, schema, profile, and model versions.

## 6. Compile and validation flow

```text
RECEIVED
  -> ANALYSIS_VALID
  -> CANDIDATES_VALID
  -> WINNER_FROZEN
  -> CARD_DRAFT
  -> CARD_VALID
  -> DECISION_CARD_READY
```

1. Load and validate profile and supplied rule configuration.
2. Route the request and resolve source authority by domain.
3. Generate a schema-valid semantic analysis through Codex CLI.
4. Generate exactly three schema-valid concept candidates through Codex CLI.
5. Apply hard gates, scores, mandatory score minimums, and tie-breaking in
   deterministic code.
6. Freeze the winner. Later stages cannot alter thesis, metaphor, primary
   action, scene module, helper, support cluster, focal point, text plan,
   composition, aspect ratio, background, or asset plan.
7. Resolve one to three approved references.
8. Compile a draft Decision Card.
9. Have a separate Codex CLI reviewer assess the Card against the frozen
   decision and policy. The reviewer cannot see competing candidates.
10. Re-run deterministic validation and write the Card only on success.

Card-only defects return `CARD_REPAIR_REQUIRED` and may regenerate wording or
the active-source manifest without changing the frozen decision. Concept defects return
`CONCEPT_REBUILD` and require a fresh candidate set. After bounded retries,
failure becomes `NO_VALID_CONCEPT`; the system never emits the best invalid
candidate.

## 7. Decision Card

The final Markdown card has these exact sections:

```markdown
# Decision Card
## Target ChatGPT Project
## Active Project Sources (already uploaded)
## Prompt
## Acceptance checklist
## Do not change
```

It is English-only. It does not include the source post, internal reasoning,
alternative concepts, or unapproved factual claims. Profiles with permanent
Project Sources receive an active-source manifest; profiles without them receive
an upload manifest. Both are minimal active sets: canonical character
reference; helper/mascot only when functionally needed; one additional
rendering, pose, project, UI, or logo source only when critical. The active set
never exceeds three files, while a Project may retain a larger permanent brand
source pack.

## 8. Human render and feedback

The operator manually pastes the validated Prompt section into the named ChatGPT
Project and generates an image. Permanent Project Sources are uploaded once
during Project setup; the Card identifies the active subset. The operator judges the
image—not the Card—and records `IMAGE_ACCEPTED` or `IMAGE_REJECTED` with an
optional note and image path.

For MVP, feedback is calibration data only. It cannot regenerate a card, change
a profile, or alter rules. A future `RejectedImageRecovery` feature may consume
the rejected image and feedback to propose a replacement Card, but is explicitly
out of scope.

## 9. Verification

- Validate all YAML files at profile load time.
- Validate every source-schema output and every runtime envelope.
- Test request routing, project normalization, three-candidate enforcement,
  hard gates, thresholds, tie-breaker, freeze, asset cap, Card validation,
  profile isolation, and file I/O.
- Convert source calibration cases into deterministic fixtures.
- Use recorded Codex JSON fixtures in unit tests; retain real Codex calibration
  runs as separate integration tests with model/version traces.

## 10. Security and version control

Commit generic source code, schemas, templates, tests, and documentation. Ignore
credentials, local Codex state, private data, unpublished posts, generated
artifacts, image outputs, feedback, production exports, real profile packs,
project-specific rules, and all reference assets.

## 11. Explicit non-goals

- direct ChatGPT automation or API image generation;
- direct Telegram, n8n, MySQL, or X integration in MVP;
- a web UI;
- automatic recovery after `IMAGE_REJECTED`;
- inter-profile inheritance.
