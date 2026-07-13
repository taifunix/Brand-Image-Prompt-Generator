# Pipeline

## Compile flow

```text
RECEIVED
  -> ANALYSIS_VALID
  -> CANDIDATES_VALID
  -> WINNER_FROZEN
  -> CARD_DRAFT
  -> CARD_VALID
  -> DECISION_CARD_READY
```

1. Load the profile selected by `global_brand_id` and validate all YAML.
2. Route the request and resolve scoped authority sources.
3. Ask Codex CLI for a schema-valid semantic analysis.
4. Ask Codex CLI for exactly three schema-valid candidates.
5. Apply deterministic hard gates, scoring, mandatory minimums, and tie-breaker.
6. Freeze the winner; later stages cannot alter its thesis, metaphor, action,
   module, helper, cluster, or composition.
7. Resolve up to three approved reference assets.
8. Compile an English Decision Card.
9. Obtain an independent structured Codex review of the draft Card.
10. Re-run deterministic Card validation and write only a valid Card.

## Failure handling

- `CARD_REPAIR_REQUIRED`: regenerate only the Card wording/manifest while
  preserving the frozen decision.
- `CONCEPT_REBUILD`: create a new candidate set; the existing frozen concept is
  not silently changed.
- `NO_VALID_CONCEPT`: stop after bounded retries; do not emit an invalid card.
- `FAILED`: stop on config, schema, adapter, or I/O error with exact diagnostics.

## Manual image feedback

After rendering, the operator can record `IMAGE_ACCEPTED` or `IMAGE_REJECTED`
with an image path and note. This is a calibration record in MVP, not a trigger
for automatic repair.
