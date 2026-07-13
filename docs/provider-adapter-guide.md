# Provider Adapter Guide

The core depends on the small `StructuredLlm` protocol, not on a vendor. The
initial production adapter launches authenticated `codex exec` with a strict
JSON output schema for analysis, candidates and independent Decision Card
review. It neither stores an API key nor hard-codes a model name.

To add OpenAI API, xAI, Anthropic or another provider, implement `analyze`,
`candidates`, and `review_card` with the same JSON contracts, then select it
from configuration. Keep temperature/retry/timeout/model settings in local,
ignored configuration. Deterministic gates, scores, freezing, manifest limits
and Card QA remain provider-independent.

There is intentionally no image-renderer adapter in this MVP. The output is a
manual ChatGPT Images Decision Card, because a ChatGPT subscription is not an
API image entitlement.
