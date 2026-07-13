# VDG File-Backed MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local multi-brand CLI that compiles `input/post.txt` into a validated English Decision Card.

**Architecture:** A Python core owns deterministic policy, validation, scoring, freeze, asset resolution, and card compilation. A Codex CLI adapter supplies structured semantic analysis, candidates, and independent Card review; file adapters are the only MVP I/O and can later be replaced by MySQL adapters.

**Tech Stack:** Python 3.12+, Typer, Pydantic v2, jsonschema, PyYAML, pytest.

## Global Constraints

- Scope every run by `global_brand_id`; real brand profiles remain local and Git-ignored.
- Preserve the supplied source schemas and use runtime envelopes for extra fields.
- Codex CLI is used only for structured semantic, candidate, and Card-review stages.
- Emit exactly three candidates before deterministic gates and scoring.
- Never emit a Decision Card unless Card QA passes; never select an invalid concept.
- Use only file adapters in MVP: post file input, Card file output, local trace artifacts.
- Git commits use clear, human-readable English messages.

---

### Task 1: Package scaffold and source contracts

**Files:**
- Create: `pyproject.toml`, `src/vdg/__init__.py`, `src/vdg/contracts/models.py`, `src/vdg/contracts/schema.py`, `tests/test_schema.py`

**Interfaces:**
- Produces `validate_json_schema(schema_path: Path, payload: dict) -> None` and typed `RunContext`, `AnalysisEnvelope`, `ConceptCandidate`, `DecisionCard` models.

- [ ] **Step 1: Write failing schema tests** for valid payload acceptance and error paths.
- [ ] **Step 2: Run** `python -m pytest tests/test_schema.py -v` **and confirm failure because package is absent.**
- [ ] **Step 3: Add package metadata, typed models, and JSON Schema validator using `Draft202012Validator`.**
- [ ] **Step 4: Run** `python -m pytest tests/test_schema.py -v` **and confirm PASS.**
- [ ] **Step 5: Commit** with `feat: add VDG runtime contracts and schema validation`.

### Task 2: Local profile template and loader

**Files:**
- Create: `src/vdg/profiles/loader.py`, `src/vdg/profiles/models.py`, `tests/test_profiles.py`
- Modify: `profiles/_template/profile.example.yaml`, `profiles/_template/README.md`

**Interfaces:**
- Produces `load_profile(profile_root: Path, brand_id: str) -> BrandProfile` and `normalize_project_id(value: str) -> str`.

- [ ] **Step 1: Write failing tests** for unknown profile, invalid YAML, brand mismatch, and `Sleepagotchi -> SLEEPAGOTCHI` normalization.
- [ ] **Step 2: Run** `python -m pytest tests/test_profiles.py -v` **and confirm failure.**
- [ ] **Step 3: Implement profile path isolation, required profile fields, registry loading, and YAML diagnostics.**
- [ ] **Step 4: Run profile tests and confirm PASS.**
- [ ] **Step 5: Commit** with `feat: add isolated brand profile loading`.

### Task 3: Request, authority, and deterministic policy engine

**Files:**
- Create: `src/vdg/core/router.py`, `src/vdg/core/authority.py`, `src/vdg/core/policy.py`, `tests/test_router.py`, `tests/test_policy.py`

**Interfaces:**
- Produces `route_request(post_text: str, source_image: bool = False) -> RequestRoute`, `evaluate_hard_gates(candidate, analysis, profile) -> GateResult`, and `score_candidates(candidates, analysis, profile) -> SelectionResult`.

- [ ] **Step 1: Write failing tests** for markers, IMAGE_EDIT routing, each required hard-gate rejection, score mandatory minimums, and tie-break order.
- [ ] **Step 2: Run** `python -m pytest tests/test_router.py tests/test_policy.py -v` **and confirm failure.**
- [ ] **Step 3: Implement routing, authority trace records, all 12 gates, formal weights, minimums, and tie-breaker.**
- [ ] **Step 4: Run targeted tests and confirm PASS.**
- [ ] **Step 5: Commit** with `feat: add routing gates and concept scoring`.

### Task 4: Codex structured adapter with deterministic fixtures

**Files:**
- Create: `src/vdg/adapters/llm.py`, `src/vdg/adapters/codex_cli.py`, `tests/fakes.py`, `tests/test_codex_adapter.py`

**Interfaces:**
- Produces protocol `StructuredLlm.generate(schema: dict, prompt: str) -> dict`, `CodexCliAdapter`, and `FixtureLlm`.

- [ ] **Step 1: Write failing tests** for schema file forwarding, malformed JSON, subprocess failure, and fixture response use.
- [ ] **Step 2: Run** `python -m pytest tests/test_codex_adapter.py -v` **and confirm failure.**
- [ ] **Step 3: Implement `codex exec --output-schema` invocation without secrets and a test fixture adapter.**
- [ ] **Step 4: Run adapter tests and confirm PASS.**
- [ ] **Step 5: Commit** with `feat: add structured Codex CLI adapter`.

### Task 5: Semantic, concept, freeze, assets, and Card compiler

**Files:**
- Create: `src/vdg/core/semantic.py`, `src/vdg/core/concepts.py`, `src/vdg/core/assets.py`, `src/vdg/handoff/card.py`, `tests/test_pipeline_units.py`

**Interfaces:**
- Produces `analyze() -> AnalysisEnvelope`, `generate_candidates() -> list[ConceptCandidate]`, `freeze() -> FrozenDecision`, `resolve_assets() -> AssetManifestEnvelope`, and `compile_card() -> DecisionCard`.

- [ ] **Step 1: Write failing tests** for exactly three candidates, freeze immutability, maximum three assets, approved asset enforcement, English Card sections, and no source-post leakage.
- [ ] **Step 2: Run** `python -m pytest tests/test_pipeline_units.py -v` **and confirm failure.**
- [ ] **Step 3: Implement the focused units around the adapter and deterministic profile policy.**
- [ ] **Step 4: Run unit tests and confirm PASS.**
- [ ] **Step 5: Commit** with `feat: compile frozen decisions into Decision Cards`.

### Task 6: Card QA, file adapters, run store, and CLI

**Files:**
- Create: `src/vdg/core/card_qa.py`, `src/vdg/adapters/files.py`, `src/vdg/core/orchestrator.py`, `src/vdg/cli.py`, `tests/test_cli_e2e.py`

**Interfaces:**
- Produces `compile_run(context: RunContext) -> CompileResult` and CLI commands `validate-profile`, `compile`, `show-chatgpt-instructions`, and `record-feedback`.

- [ ] **Step 1: Write failing end-to-end tests** using `FixtureLlm` for an organic post, sponsored series, card-only repair, no-valid-concept, and a complete JSON trace.
- [ ] **Step 2: Run** `python -m pytest tests/test_cli_e2e.py -v` **and confirm failure.**
- [ ] **Step 3: Implement independent Card reviewer, bounded retries, atomic output write, local `runs/<run_id>` store, and Typer commands.**
- [ ] **Step 4: Run e2e tests and confirm PASS.**
- [ ] **Step 5: Commit** with `feat: add file-backed VDG CLI workflow`.

### Task 7: NAVIGATOR local example profile, calibration fixtures, and docs

**Files:**
- Create locally (Git-ignored): `profiles/NAVIGATOR/`, `profiles/NAVIGATOR/projects/SLEEPAGOTCHI/`
- Create: `tests/fixtures/`, `tests/test_calibration.py`, `docs/cli.md`, `docs/configuration.md`, `docs/provider-adapter.md`, `docs/image-edit.md`, `docs/qa-and-repair.md`, `docs/testing.md`, `docs/migration.md`
- Modify: `README.md`, `progress.md`

**Interfaces:**
- Produces a locally runnable NAVIGATOR profile and documented organic/sponsored runs.

- [ ] **Step 1: Write calibration tests** for all supplied positive/negative case IDs, profile isolation, and IMAGE_EDIT immutability.
- [ ] **Step 2: Run** `python -m pytest tests/test_calibration.py -v` **and confirm failure.**
- [ ] **Step 3: Create the local Navigator mapping from the supplied source package, fixtures, and complete operating documentation.**
- [ ] **Step 4: Run** `python -m pytest -v` **and confirm PASS; run a fixture-backed `nvc compile` into ignored output.**
- [ ] **Step 5: Commit only generic code/tests/docs** with `docs: document VDG operation and verification`; do not add real profile packs or assets.

## Self-review

- **Spec coverage:** Tasks 1–7 cover contracts/configuration, multi-profile isolation, all decision stages, CLI, manual handoff, Card QA, feedback recording, calibration, and documentation. Direct MySQL/n8n/Telegram/image automation and rejected-image recovery remain intentionally excluded.
- **Placeholder scan:** No implementation-step placeholders are present; each task has explicit files, interfaces, tests, commands, and a commit message.
- **Type consistency:** `RunContext` starts every compile, `BrandProfile` scopes policy, `StructuredLlm` supplies only semantic/candidate/review payloads, and `CompileResult` is consumed by file sink and CLI.
