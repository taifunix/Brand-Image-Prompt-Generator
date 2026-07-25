# Navigator Visual Decision Generator (VDG)

## Product role

VDG is a local, multi-brand visual-decision subsystem inside TwitterStudio. It
receives a publication-ready post, compiles an approved visual decision, and
returns a Decision Card for manual generation in ChatGPT Images. It deliberately
separates semantic and visual decision-making from image rendering.

Its parent-system feature contract is
`C:\Users\Vibecoder\!MyProjects\TwitterStudio\docs\features\navigator-visual-decision-generator.md`.

The formal product and architecture source is the unmodified Navigator Visual
Compiler package under `Navigator_Visual_Compiler/`. When this
document conflicts with formal source schemas, Source Authority, or the Conflict
Register, that source wins unless it is technically impossible to implement.

## Supported entry boundaries

File compilation remains the local development contract:

```text
input/post.txt -> nvc compile -> output/decision-card.md
```

Required CLI context is `global_brand_id`; `project_id` is optional. Integration
mode is inferred from `[SPONSORED]` and `[SPONSORED_SERIES]` markers.

Two MySQL-backed production adapters are also live:

- `mysql-worker` handles enabled approved final posts through
  `content_final_posts.external_text_prompt_*`; n8n owns their final-package
  delivery and publication.
- `manual-prompt-worker` handles control-chat-only requests through
  `manual_visual_prompt_requests`; the TwitterStudio control bot delivers the
  resulting prompt directly to the final-post chat.

The output is an English Decision Card or its extracted renderer prompt, not
an image. Its upload manifest tells an operator exactly which files to attach
in the target ChatGPT Project.

## TwitterStudio integration

VDG has no direct Telegram, n8n, or X adapter. It writes only its MySQL prompt
and status fields. TwitterStudio owns delivery: n8n for final-post external
prompts and the local control bot for isolated manual requests. The file CLI
remains a contract-compatible local development path.

## Multi-brand rule

Every request is constrained by `global_brand_id`. Each profile owns its own:

- canonical reference assets;
- brand registries and locks;
- scene configuration;
- ChatGPT Project instructions;
- project packs and sponsored-series continuity state.

Profiles do not inherit assets or policy from other brands in the MVP.
Real profiles and their assets remain local; Git carries a generic template and
the validation contracts needed to add a new profile consistently.

## Required pipeline

```text
Input -> Request Router -> Source Resolution -> Semantic Analyzer
-> Message Function / Visual Grammar / Scene Module
-> exactly three Concept Candidates -> Hard Gates -> Weighted Scoring
-> Tie-breaker -> Frozen Decision -> Asset Resolver -> Decision Card
-> independent Decision Card QA -> validated Decision Card
```

Codex CLI performs the semantic stages and independent Card review through
structured JSON responses. Deterministic code performs validation, gates,
scoring, tie-breaking, freeze, asset selection, and compilation.

## Quality model

`DecisionCardValidation` is mandatory before a card becomes operator-visible.
It combines an independent Codex review with deterministic checks of schemas,
locks, facts, asset allowlists, text budgets, freeze invariants, and the
three-reference maximum.

The operator assesses only the generated image. For MVP, `IMAGE_ACCEPTED` and
`IMAGE_REJECTED` notes are stored as manual calibration feedback. Automatic
recovery from rejected images is planned but explicitly out of scope.

## Out of scope for MVP

- automated image generation through ChatGPT or an API;
- direct Telegram, n8n, or X connectivity;
- automatic repair/regeneration from an image rejection;
- a web interface;
- profile inheritance across brands.
