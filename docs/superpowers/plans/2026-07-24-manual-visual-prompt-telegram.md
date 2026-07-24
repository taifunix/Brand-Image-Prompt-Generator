# Manual Visual Prompt Telegram Route Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a manual-only Telegram flow that sends original post text and a validated VDG Image 2.0 prompt to the existing final-post chat without entering TwitterStudio publication tables.

**Architecture:** A dedicated MySQL queue is the only n8n-to-VDG boundary. The existing `wf1` receives the shared bot updates and gains a narrow manual-session router before text ingestion. A new delivery workflow sends READY records to the existing final-post chat. VDG gets a separate repository and command, so it cannot read `content_final_posts`.

**Tech Stack:** MySQL 8, n8n MySQL/Code/HTTP Request nodes, existing Telegram bot, Python 3.12, Typer, PyMySQL, pytest.

## Global Constraints

- [ ] Scope every request by canonical `globalbd_id`; an account handle must resolve uniquely or stop.
- [ ] Both sponsored modes require `visual_project_id` before confirmation.
- [ ] Never write `content_raw_inputs`, `content_operator_requests`, `content_final_posts`, calendar, or publication queue data.
- [ ] Validate the Decision Card before writing `renderer_prompt`.
- [ ] Delivery retry must reuse READY output and never invoke VDG.
- [ ] Preserve VDG’s fifteen-minute attempt timeout and three-generation-attempt cap.
- [ ] Update the TwitterStudio design specification in an authorised TwitterStudio editing session before deployment; this workspace cannot write that neighbouring directory.

---

### Task 1: Create the isolated MySQL queue

**Files:**
- Create: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/_tools/2026-07-24_manual_visual_prompt_schema.sql`
- Modify: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/docs/superpowers/specs/2026-07-24-manual-visual-prompt-telegram-design.md`
- Test: `SHOW CREATE TABLE twitter_posting_studio.manual_visual_prompt_requests`

**Consumes:** resolved account, visual mode, optional project ID, original post, and Telegram session data.

**Produces:** `manual_visual_prompt_requests` with `PENDING`, `PROCESSING`, `READY`, `DELIVERED`, `ERROR`, and `CANCELLED` statuses.

- [ ] **Step 1: Prove the table is absent before migration**

Run: `node _tools/db.js "SHOW TABLES LIKE 'manual_visual_prompt_requests'"`.

Expected: no row.

- [ ] **Step 2: Write the migration with these columns and constraints**

```sql
CREATE TABLE twitter_posting_studio.manual_visual_prompt_requests (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  request_status ENUM('PENDING','PROCESSING','READY','DELIVERED','ERROR','CANCELLED') NOT NULL DEFAULT 'PENDING',
  claim_token CHAR(36) NULL, claimed_at DATETIME NULL,
  telegram_chat_id VARCHAR(64) NOT NULL, telegram_user_id VARCHAR(64) NOT NULL,
  source_session_id BIGINT UNSIGNED NOT NULL, source_message_id VARCHAR(64) NULL,
  globalbd_id VARCHAR(128) NOT NULL, twitter_login VARCHAR(255) NOT NULL,
  visual_integration_mode ENUM('ORGANIC','SPONSORED','SPONSORED_SERIES') NOT NULL,
  visual_project_id VARCHAR(128) NULL, post_text TEXT NOT NULL,
  renderer_prompt MEDIUMTEXT NULL, error_code VARCHAR(80) NULL, error_text VARCHAR(500) NULL,
  delivery_chat_id VARCHAR(64) NULL, delivery_message_id VARCHAR(64) NULL, delivered_at DATETIME NULL,
  dedupe_key CHAR(64) NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id), UNIQUE KEY uq_manual_visual_prompt_dedupe (dedupe_key),
  KEY ix_manual_visual_prompt_status (request_status, created_at),
  CONSTRAINT chk_manual_visual_prompt_project CHECK ((visual_integration_mode='ORGANIC' AND visual_project_id IS NULL) OR (visual_integration_mode IN ('SPONSORED','SPONSORED_SERIES') AND visual_project_id IS NOT NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

- [ ] **Step 3: Apply and verify**

Run: `node _tools/db.js "SOURCE _tools/2026-07-24_manual_visual_prompt_schema.sql"`, then `node _tools/db.js "SHOW CREATE TABLE twitter_posting_studio.manual_visual_prompt_requests"`.

Expected: unique dedupe key, status index, and sponsored-project check are present.

- [ ] **Step 4: Commit the TwitterStudio migration and specification**

Run: `git add _tools/2026-07-24_manual_visual_prompt_schema.sql docs/superpowers/specs/2026-07-24-manual-visual-prompt-telegram-design.md && git commit -m "feat: add isolated manual visual prompt queue"`.

Expected: human-readable English commit; if the folder has no Git worktree, document that in `progress.md`.

### Task 2: Add a separate VDG manual worker

**Files:**
- Modify: `src/vdg/adapters/mysql.py`
- Modify: `src/vdg/cli.py`
- Modify: `tests/test_mysql_adapter.py`
- Modify: `README.md`
- Modify: `progress.md`

**Consumes:** a `PENDING` manual queue row.

**Produces:** `nvc manual-prompt-worker` that reads and writes only the manual queue.

- [ ] **Step 1: Write failing tests**

```python
def test_manual_repository_claims_only_pending_row(): ...
def test_manual_repository_ready_requires_claim_token(): ...
def test_manual_repository_never_queries_content_final_posts(): ...
def test_manual_repository_sanitizes_error_text(): ...
```

Run: `.\.venv\Scripts\python -m pytest tests/test_mysql_adapter.py -q`.

Expected: FAIL because `ManualVisualPromptRepository` is missing.

- [ ] **Step 2: Implement the narrow adapter**

Define `ManualVisualPromptJob(request_id, post_text, globalbd_id, visual_integration_mode, visual_project_id)` and `ManualVisualPromptRepository`. `pending`, `claim`, `claimed_job`, `touch_processing`, `ready`, `error`, and `fail_stale` must use only `manual_visual_prompt_requests`; claim/update SQL must require `id`, `request_status`, and `claim_token` where relevant. Add `ManualVisualPromptPoller` with `retries=3` and the existing safe-error policy.

- [ ] **Step 3: Add the Typer command**

```python
@app.command("manual-prompt-worker")
def manual_prompt_worker(..., once: bool = typer.Option(False, "--once")) -> None:
    ...
```

Compile using `compile_post`, enforce `PROCESSING_TIMEOUT_SECONDS`, and save only `extract_render_prompt(result.card)` after successful Card QA.

- [ ] **Step 4: Verify the implementation**

Run: `.\.venv\Scripts\python -m pytest tests/test_mysql_adapter.py tests/test_cli_e2e.py -q` and `.\.venv\Scripts\nvc.exe manual-prompt-worker --help`.

Expected: tests pass; help shows `--once`, `--batch-size`, and `--poll-seconds`.

- [ ] **Step 5: Commit VDG code and docs**

Run: `git add src/vdg/adapters/mysql.py src/vdg/cli.py tests/test_mysql_adapter.py README.md progress.md && git commit -m "feat: add isolated manual visual prompt worker"`.

### Task 3: Add the minimal control-chat wizard route

**Files:**
- Modify: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/workflow/wf1_live.json`
- Create: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/_tools/_patch_wf1_manual_visual_prompt.js`
- Create: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/_tools/test_wf1_manual_visual_prompt.js`

**Consumes:** existing Telegram update stream and `telegram_operator_sessions`.

**Produces:** `MANUAL_VISUAL_PROMPT` sessions and confirmed inserts into only the manual queue.

- [ ] **Step 1: Write an exported-workflow regression test**

```js
assert.match(serializedWorkflow, /MANUAL_VISUAL_PROMPT/);
assert.match(serializedWorkflow, /Generate Prompt/);
assert.doesNotMatch(manualBranchCode, /content_final_posts|content_raw_inputs|content_operator_requests/);
```

Run: `node _tools/test_wf1_manual_visual_prompt.js`.

Expected: FAIL before the patch.

- [ ] **Step 2: Implement the `wf1` patch through a Node JSON patch script**

Add `Generate Prompt` below the current `Create` entry. Before generic message ingest, route only callbacks/text for `session_kind='MANUAL_VISUAL_PROMPT'` through:

```text
WAITING_ACCOUNT -> WAITING_MODE -> WAITING_PROJECT (sponsored only)
-> WAITING_TEXT -> READY_TO_CONFIRM -> SUBMITTED
```

Account accepts numeric global brand ID or handle without `@`; it must resolve exactly one managed account. Buttons set `ORGANIC`, `SPONSORED`, or `SPONSORED_SERIES`. Confirm inserts one request with a SHA-256 session/version dedupe key. Cancel only cancels the session. Callback data includes session ID and version.

- [ ] **Step 3: Validate and deploy the one changed existing workflow**

Run: `node --check _tools/_patch_wf1_manual_visual_prompt.js`, `node _tools/test_wf1_manual_visual_prompt.js`, `node _tools/n8n.js get tvme43jzumaVos1k workflow/wf1_before_manual_visual_prompt.json`, then `node _tools/n8n.js update tvme43jzumaVos1k workflow/wf1_live.json`.

Expected: wf1 is the only existing workflow modified; post text cannot reach generic ingest when the wizard session is active.

- [ ] **Step 4: Commit**

Run: `git add workflow/wf1_live.json _tools/_patch_wf1_manual_visual_prompt.js _tools/test_wf1_manual_visual_prompt.js && git commit -m "feat: add manual visual prompt control wizard"`.

### Task 4: Create the READY-to-final-chat delivery workflow

**Files:**
- Create: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/_tools/_build_manual_visual_prompt_delivery.js`
- Create: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/workflow/manual_visual_prompt_delivery.json`
- Create: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/_tools/test_manual_visual_prompt_delivery.js`

**Consumes:** one READY manual queue row with renderer prompt.

**Produces:** one message in the existing final-post chat and a conditional `DELIVERED` update.

- [ ] **Step 1: Write a formatter test**

```js
assert.match(message.text, /POST\nOriginal text/);
assert.match(message.text, /IMAGE 2.0 PROMPT\nEnglish prompt/);
assert.equal(message.reply_markup, undefined);
```

Run: `node _tools/test_manual_visual_prompt_delivery.js`.

Expected: FAIL before builder exists.

- [ ] **Step 2: Build a scheduled workflow**

Use Schedule Trigger, MySQL select/claim/select-claimed, Code formatter, Telegram HTTP Request `sendMessage`, and conditional MySQL mark-delivered. Reuse the existing wf8 final-post chat setting. The formatter must emit exactly:

```text
🖼 Manual visual prompt #<id>

Account: @<handle> · globalbd_id: <id>
Mode: <Standard|Sponsor|Sponsor Series>
Project: <project>  # sponsored only

POST
<post_text>

IMAGE 2.0 PROMPT
<renderer_prompt>
```

On Telegram failure, return the same claimed record to READY; never create or trigger VDG work.

- [ ] **Step 3: Check and deploy**

Run: `node --check _tools/_build_manual_visual_prompt_delivery.js`, `node _tools/test_manual_visual_prompt_delivery.js`, then `node _tools/n8n.js update <new-workflow-id> workflow/manual_visual_prompt_delivery.json`.

Expected: all workflow SQL targets `manual_visual_prompt_requests` only.

- [ ] **Step 4: Commit**

Run: `git add _tools/_build_manual_visual_prompt_delivery.js _tools/test_manual_visual_prompt_delivery.js workflow/manual_visual_prompt_delivery.json && git commit -m "feat: deliver manual visual prompts to final chat"`.

### Task 5: Verify isolation end-to-end and document it

**Files:**
- Modify: `README.md`
- Modify: `progress.md`
- Modify: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/README.md`
- Modify: `C:/Users/Vibecoder/!MyProjects/TwitterStudio/progress.md`

**Consumes:** deployed queue, worker, wizard, and delivery workflow.

**Produces:** evidence that Standard, Sponsor, and Sponsor Series deliver the original post and prompt without publishing-side records.

- [ ] **Step 1: Run the full VDG suite**

Run: `.\.venv\Scripts\python -m pytest --basetemp .pytest-tmp-manual-prompt -p no:cacheprovider -q`.

Expected: full suite passes.

- [ ] **Step 2: Run three control-chat requests**

Submit one Standard, one Sponsor, and one Sponsor Series request. For each, inspect `request_status`, original post length, prompt length, and `delivery_message_id` in `manual_visual_prompt_requests`.

Expected: each is DELIVERED; sponsored requests have project IDs.

- [ ] **Step 3: Prove it did not enter publication state**

Run a MySQL count query for the exact unique test text in `content_raw_inputs` and `content_final_posts`.

Expected: both counts are zero.

- [ ] **Step 4: Exercise error safety**

Confirm missing sponsored project is rejected before queue insertion; make one profile resolution fail and verify ERROR/no delivery; simulate Telegram send failure and verify READY retains the same prompt.

- [ ] **Step 5: Record commands and results, then commit VDG docs**

Run: `git add README.md progress.md && git commit -m "docs: record manual visual prompt verification"`.

