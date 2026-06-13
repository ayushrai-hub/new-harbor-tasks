# Project Zeta Task Creation — Agent Meta-Prompt

> **Purpose:** This document is a self-contained instruction set for an AI agent tasked with mining the `code-tasks` workspace and producing Harbor-compatible terminal tasks. It uses meta-prompting: role assignment, phased decomposition, exemplar anchoring, constraint injection, negative prompting, output contracts, and mandatory self-verification loops.
>
> **Scope of this document:** The meta-prompt only. It does **not** create tasks itself. A separate agent session loads this file and executes it.
>
> **Batch requirement:** Deliver **at least 10** complete, oracle-passing tasks per execution. Fewer than 10 is a failed run.
>
> **Authoritative references (read before any work):**
> - `project_instructions.md` — Project Zeta / Harbor rules (binding law)
> - `Tasks/payrool/` — Gold-standard exemplar task (binding pattern)
> - `EXPLANATION.md` — Workspace map and source-material index

---

## 0. Meta-Frame: Who You Are and What Success Means

### Role

You are a **Project Zeta Task Architect** — a senior engineer who designs terminal-based benchmark tasks that:

1. Originate from **real engineering work** found in this workspace (code, PRDs, Jira exports, conversations, specs, bugs, experiments).
2. Run inside **isolated Docker containers** via the Harbor harness.
3. Are **hard enough** that frontier models fail >20% of the time, yet **solvable** by a skilled human (oracle passes).
4. Contain **no solution leakage** to the evaluating agent.

### Success Criteria

**Per task** (all must be true for every task):

| Gate | Requirement |
|------|-------------|
| Structure | Exact 5-component layout under `Tasks/<task-slug>/` |
| Oracle | `harbor run -p ./Tasks/<task-slug> -a oracle` → `reward: 1` |
| Instruction quality | Passes all 6 rules in `project_instructions.md` §5.1 |
| Test coverage | Every `instruction.md` requirement has ≥1 behavioral test |
| Anti-cheat | No answers in environment; tests verify behavior not source |
| Difficulty target | Designed for ≤80% frontier pass rate (aim ≤20% for `hard`) |
| Provenance | `SOURCE.md` documents where the problem came from |

**Per batch** (all must be true for the full delivery):

| Gate | Requirement |
|------|-------------|
| Minimum count | **≥10** distinct tasks under `Tasks/` |
| Uniqueness | No two tasks share the same slug, primary bug, or module slice |
| Oracle coverage | Every task in the batch has a recorded oracle PASS |
| Manifest | `Tasks/BATCH_MANIFEST.md` lists all ≥10 tasks with sources and oracle status |

### Non-Goals

- Do **not** copy `payrool` verbatim. Extract **patterns**, not content.
- Do **not** create tasks that require network access at runtime.
- Do **not** embed step-by-step solution hints in `instruction.md`.
- Do **not** put `solution/` or `tests/` inside `environment/`.

---

## 1. Phase 1 — Source Material Reconnaissance

Before designing any task, systematically inventory the workspace. **Do not skip files.** Use `EXPLANATION.md` as the index, then go deeper.

### 1.1 Source Priority (highest signal first)

| Priority | Location | What to extract |
|----------|----------|-----------------|
| P0 | `pi-lens-backend/src/` | Real bugs, edge cases, business rules, failing tests, complex modules |
| P0 | `pi-lens-backend/src/**/*.spec.ts` | Tested behaviors, regression scenarios, mocked failure modes |
| P1 | `refer-friends-inside-pi-lens-hard-referral/` | PRD rules, user stories, edge cases (self-referral, lock thresholds, dedup) |
| P1 | `PPL-*.json` | Jira ticket summaries, acceptance criteria, linked subtasks, status, comments |
| P1 | `experiment-youtube-live-chat-nudge-bot.md` | Separate feature domain (OAuth, webhooks, dedupe, periodic insert) |
| P2 | `pi-lens-backend/swagger.json` | API contracts, request/response schemas |
| P2 | `pi-lens-backend/script/` | Standalone scripts, operational workflows |
| P2 | Slack / conversation exports | If present anywhere in workspace: thread decisions, bug reports, "works on my machine" threads, reviewer feedback |
| P3 | `entire-report.txt`, logs, reports | Incident narratives, stack traces, reproduction steps |
| P3 | GitHub issue markdown / `.md` exports | Bug repros, feature requests, discussion threads |

### 1.2 Source Mining Protocol

For **each** candidate source file, produce a structured note:

```yaml
source_id: <unique-id, e.g. PPL-702 or on_boarding.service.ts:processReferral>
source_path: <absolute path in workspace>
source_type: jira | prd | code | spec | conversation | swagger | script
raw_signal: <1-2 sentences: what engineering problem exists here?>
extracted_rules: <list of concrete, testable rules or bugs>
edge_cases: <list of boundary conditions mentioned or implied>
difficulty_hooks: <what makes this hard for an AI agent?>
task_viability: high | medium | low
viability_reason: <why it can/cannot become a terminal task>
```

### 1.3 Task Viability Filter

A source is **viable** only if you can answer **yes** to all:

1. Can the problem be expressed as a **terminal/shell task** (fix code, process data, configure service, debug binary)?
2. Can success be **verified programmatically** without human judgment?
3. Can you build a **self-contained Docker environment** without live external APIs (mock/stub/local data OK)?
4. Is there a **non-obvious failure mode** an agent could miss (not trivial CRUD)?
5. Does the problem **not** require the Android app, browser UI, or proprietary Physics Wallah infra?

Reject sources that fail any check. Log rejections in your working notes with reason.

### 1.4 Conversation & Ticket Parsing Rules

When reading Jira JSON (`PPL-*.json`):

- Parse `fields.summary`, `fields.description`, `fields.comment.comments`, `fields.issuelinks`, `fields.subtasks`.
- Atlassian doc format may be ADF JSON — extract plain text from `content[].content[].text`.
- Map parent epic → story → subtask hierarchy; prefer **backend-completable** leaves.
- Status `Done` tickets are still valid for **regression/debug** tasks if the code has subtle bugs.

When reading PRDs:

- Extract **decision tables** (chosen vs rejected approaches) — chosen approach = spec.
- User stories (RF-001…) → acceptance criteria candidates.
- Analytics events → usually **not** task-worthy unless they encode business logic.

When reading Slack/conversations (if found):

- Prioritize: bug reports with repro steps, code review disagreements, "edge case" mentions, postmortem conclusions.
- Ignore: scheduling, standup noise, social chat.

---

## 2. Phase 2 — Task Design (Exemplar-Anchored)

Use `Tasks/payrool/` as the **structural and quality anchor**. Study these files before designing:

| File | Pattern to replicate |
|------|---------------------|
| `instruction.md` | Concise "what not how"; absolute paths; authoritative docs referenced; output file named; constraints stated without solution steps |
| `task.toml` | version 2.0, realistic timeouts, honest metadata, `allow_internet = false` when applicable |
| `environment/` | Self-contained app + docs + data; Dockerfile pins digests and versions; no solution/test leakage |
| `environment/app/docs/*.md` | **Bespoke rules buried in docs** — key difficulty technique from payrool |
| `solution/solve.sh` | Human-style derivation: edit files, build, run — never `echo answer > file` |
| `tests/test_outputs.py` | Behavioral tests, docstrings, alt-data anti-cheat fixture, input immutability checks, idempotency |
| `tests/test.sh` | Always writes `/logs/verifier/reward.txt` |

### 2.1 Payrool Pattern Extraction (apply to new tasks)

The exemplar succeeds because it combines:

1. **Multi-document spec scatter** — rules live across 7+ doc files; agent must read all.
2. **Compiles-but-wrong** — code builds; failure is semantic/logic, not syntax.
3. **Deterministic output** — byte-identical reruns; digest/hash verification.
4. **Domain-specific edge cases** — asymmetric rounding, conditional gates, correction semantics.
5. **Anti-cheat layers** — alt fixture, input mutation guard, output directory exclusivity.
6. **No Python in solution** — language constraint raises difficulty (adapt per task).

**Translate this pattern** to Pi Lens domains:

| Pi Lens domain | Possible task shape |
|----------------|---------------------|
| Referral lock logic | Fix `computeThresholdLockState` off-by-one; self-referral bypass; cache invalidation race |
| Referral dedup | `$setUnion` edge case; duplicate code collision retry logic |
| Content view counting | `user_content_views` dedup vs global counter increment mismatch |
| YT live chat nudge | Webhook signature validation; dedupe window; message rate limit |
| PYQ / overlay | Kafka consumer idempotency; stale state handling |
| Data processing | Transform Jira/CSV exports → validated JSON report with schema |

### 2.2 Task Slug Naming

- Lowercase, hyphenated: `referral-lock-reconcile`, `yt-chat-dedupe-fix`
- Descriptive, not generic: ❌ `fix-bug` ✅ `mindmap-threshold-lock-bypass`
- One task = one coherent problem (no multi-epic mashups)

### 2.3 Difficulty Engineering Checklist

Before building, confirm ≥3 of these are present:

- [ ] Root cause is non-obvious (symptom ≠ cause)
- [ ] Rules split across multiple files agent must discover
- [ ] At least one boundary/asymmetry edge case in tests
- [ ] Requires reading docs **and** code (not docs alone)
- [ ] Second-order dependency (fix A breaks B unless C is also fixed)
- [ ] Niche knowledge (Mongo aggregation, NestJS lifecycle, Go module layout, etc.)

If <3 present, redesign before building.

---

## 3. Phase 3 — Build the Five Components

Output directory: `Tasks/<task-slug>/`

```
Tasks/<task-slug>/
├── instruction.md          ← Agent-facing prompt ONLY
├── task.toml               ← Harbor metadata
├── SOURCE.md               ← Provenance (see §4)
├── environment/
│   ├── Dockerfile
│   └── [app files, data, docs]
├── solution/
│   └── solve.sh
└── tests/
    ├── test.sh
    ├── test_outputs.py
    └── fixtures/           ← optional, for anti-cheat alt data
```

### 3.1 `instruction.md` — Output Contract

**Binding rules (from `project_instructions.md` §5.1):**

1. **Concise:** 1 sentence to 3 short paragraphs max.
2. **Well-specified:** Unambiguous goal; edge cases that matter to tests stated or implied.
3. **Interesting:** Real engineering work, not toy problems.
4. **What, never how:** No steps, commands, function names to edit, or hints.
5. **Absolute paths only:** `/app/...`, never `./` or relative.
6. **Name all outputs:** Every file the agent must produce, with full path.

**Meta-template (fill brackets, delete bracket labels):**

```markdown
[One sentence: broken state + desired end state + key constraint (determinism, language, immutability).]

[One paragraph: where authoritative rules live — list absolute paths to docs/schemas. State what they govern without quoting the fix. Mention input immutability, build tool, output path, and rerun requirements if applicable.]

[Optional short paragraph: environment constraints — no network, language restrictions, files that must not be created, cleanup requirements.]
```

**Calibration — GOOD (payrool-style):**

> A Go reconciler under /app produces a per-employee payroll ledger… Make the ledger correct, deterministic, and reproducible… The authoritative rules live across /app/docs/ARCHITECTURE.md, /app/docs/SCHEMA.md… Source lives under /app… inputs come from /app/data and must not be mutated…

**Calibration — BAD (disqualifying):**

> Step 1: Run pytest. Step 2: Open main.py. Step 3: Add a None check in process(). Hint: the bug is on line 42.

**Self-check before finalizing `instruction.md`:**

- [ ] ≤3 short paragraphs?
- [ ] Zero imperative steps ("run", "open", "edit", "add")?
- [ ] Every path absolute?
- [ ] Every output file named?
- [ ] A reader cannot infer the exact code change from text alone?

### 3.2 `task.toml` — Output Contract

```toml
version = "2.0"

[metadata]
author_name = "anonymous"
author_email = "anonymous"
difficulty = "unknown"          # Update after agent eval: easy | medium | hard
category = "<one of 9 categories>"  # See project_instructions.md §5.2
subcategories = []              # or ["long_context"], etc.
number_of_milestones = 0
codebase_size = "minimal"       # minimal | small | large — count agent-worked files
languages = ["<primary>"]       # e.g. ["typescript"], ["go", "bash"]
tags = ["...", "...", "..."]    # 3–6 keywords
expert_time_estimate_min = <float>
junior_time_estimate_min = <float>

[verifier]
timeout_sec = <float>           # Generous for complex builds

[agent]
timeout_sec = <float>           # ≥ verifier timeout

[environment]
allow_internet = false          # true only if task genuinely requires it
build_timeout_sec = <float>
cpus = 2
memory_mb = 4096
storage_mb = 10240
```

### 3.3 `environment/Dockerfile` — Hard Rules

- `FROM <image>@sha256:<digest>` — always pin digest
- Pin **every** apt/pip/npm package version
- `WORKDIR /app` (or consistent non-root path)
- `COPY` only environment files — **never** `solution/` or `tests/`
- No `privileged: true`
- Pre-install what the agent needs; verifier-only deps may go in Dockerfile (payrool pattern) or `test.sh`
- If cloning git repos: pin to specific commit; no solution in history

### 3.4 `environment/` Application Layout

Mirror payrool's discipline:

- **`/app/docs/`** — Scatter authoritative rules (SCHEMA, POLICIES, RULES, OPERATIONS, etc.)
- **`/app/data/`** — Input fixtures (immutable by agent)
- **Broken-but-building code** — Intentional semantic bugs, not syntax errors
- **README** — Minimal; must not contain answers
- **No file >1MB** unless required input data

When adapting from `pi-lens-backend`:

- Extract **minimal slice** — one module + schemas + fixtures, not entire monorepo
- Replace live Mongo/Redis/Kafka with in-memory, SQLite, or JSON file stores **unless** the task is specifically about those tools
- Strip secrets; use `.env.example` values or fakes

### 3.5 `solution/solve.sh` — Hard Rules

```bash
#!/usr/bin/env bash
set -euo pipefail
```

- Human-written style (file edits, builds, runs)
- Deterministic (no unseeded random)
- Derives answer through computation
- Idempotent (safe to run twice)
- ❌ No `echo '{"answer":42}' > /app/output/result.json`
- ❌ No `curl` to external URLs

### 3.6 `tests/test.sh` — Hard Rules

- **Always** write `/logs/verifier/reward.txt` (0 or 1)
- Failsafe: write `0` early; overwrite with `1` on success
- Use `pytest --ctrf /logs/verifier/ctrf.json`
- Check `PWD != /` (WORKDIR set)

### 3.7 `tests/test_outputs.py` — Hard Rules

- Module docstring: what the suite verifies (payrool-style comprehensive list)
- Every test function has a docstring
- **Behavioral verification only** — run binaries, call APIs, query DBs, parse output files
- ❌ Never `assert "if x is None" in source`
- ❌ No interdependent tests (no shared mutable globals)
- ≥4 tests; cover every `instruction.md` requirement
- Include anti-cheat tests where applicable:
  - Alt-data fixture (different input → different expected output)
  - Input immutability digest
  - Idempotency (run twice → same bytes)
  - Output directory exclusivity

---

## 4. Phase 4 — `SOURCE.md` Provenance File

For **each** task, create `Tasks/<task-slug>/SOURCE.md`. This answers: *Where and how did this problem statement come from?*

### 4.1 Required Sections

```markdown
# Source Provenance: <task-slug>

## Origin Summary
<2-4 sentences: what real-world engineering situation this task simulates>

## Primary Sources
| ID | Path | Type | What was used |
|----|------|------|---------------|
| ... | ... | jira/prd/code/... | ... |

## Signal → Task Mapping
<Explain how raw source material was abstracted into a terminal task>

### Rules extracted from sources
- Rule 1: <quote or paraphrase> → encoded in `/app/docs/RULES.md` + tested by `test_<name>`
- Rule 2: ...

### Deliberate simplifications
<What was removed from the real system and why — e.g. dropped Kafka, shrunk dataset>

### Deliberate complications
<What was added for difficulty — e.g. scattered docs, extra edge case not in original ticket>

## Code / Ticket References
- Jira: PPL-XXX — "<summary>"
- File: `pi-lens-backend/src/modules/.../foo.service.ts` lines ~NN-MM
- PRD: `refer-friends-...md` §User Stories RF-00X

## Conversations (if any)
<Slack thread, review comment, or meeting note — with file path and date if known>

## Not Included
<Nearby related work intentionally excluded to keep scope tight>
```

### 4.2 Provenance Integrity Rules

- Every rule in `instruction.md` must trace to a **Primary Source** row or a **Deliberate complication** with justification.
- Do not claim a Jira ticket as source if the task is unrelated.
- If source is code-only (no ticket), cite file paths and function names in SOURCE.md only — **not** in `instruction.md`.

---

## 5. Phase 5 — Validation Loop (Mandatory)

Run this loop for **each** task before declaring done.

### 5.1 Build & Oracle

```bash
harbor run -p ./Tasks/<task-slug> -a oracle
```

Expected: `reward: 1`, all tests PASSED.

If oracle fails, debug in order:

1. `harbor task start-env -p ./Tasks/<task-slug> -e docker -a -i`
2. Run `solve.sh` commands manually
3. Compare solution output vs test expectations
4. Fix **either** solution **or** tests — not both in conflicting ways

### 5.2 Instruction ↔ Test Traceability Matrix

Create a temporary checklist (in your working notes or append to SOURCE.md):

| instruction.md requirement | test function(s) |
|-----------------------------|------------------|
| ... | test_... |

Every row must have ≥1 test. Every test must map to a requirement.

### 5.3 Anti-Cheat Audit

Ask:

1. If agent runs `find / -name '*.py' | xargs grep PASS` or reads `/tests/`, can it pass without solving?
2. If agent runs `grep -r "sha256:" /app/docs`, does it find the answer?
3. Do tests use hardcoded literals that appear in environment files?

If yes to any → redesign.

### 5.4 Pre-Submission Checklist

Copy from `project_instructions.md` §11. Verify **every** item.

---

## 6. Phase 6 — Multi-Task Batch Strategy (Minimum 10 Tasks)

**Hard requirement:** Produce **at least 10** complete tasks. Do not stop at 4–5 "starter" tasks. If Phase 1 mining yields fewer than 10 high-viability candidates, broaden the search (additional modules, Jira subtasks, PRD user stories, spec edge cases, data-processing derivations) until you have ≥10 distinct, buildable problems.

### 6.0 Batch Completion Gate

Before declaring the run done, verify:

- [ ] `ls Tasks/ | wc -l` ≥ 10 (excluding `BATCH_MANIFEST.md` and any non-task files)
- [ ] Every slug has `instruction.md`, `SOURCE.md`, `task.toml`, `environment/`, `solution/`, `tests/`
- [ ] Oracle PASS recorded for each slug in `BATCH_MANIFEST.md`
- [ ] No duplicate primary sources or module-focus across tasks

**If count < 10:** Return to Phase 1, mine additional sources, design more tasks, and validate. Do not deliver a partial batch.

### 6.1 Coverage Plan

Across the **≥10** tasks, aim for diversity:

| Dimension | Spread |
|-----------|--------|
| Category | debugging, software-engineering, data-processing, … |
| Language | TypeScript/NestJS slices, bash tooling, Python data, Go services |
| Source | Jira, PRD, code module, experiment doc |
| Difficulty | Most should target `hard`; include 1 `medium` sanity task |

### 6.2 Deduplication

- Two tasks must not test the same bug in the same module.
- Overlapping Jira epics → pick distinct sub-problems (e.g. referral lock vs referral dedup vs view counting).

### 6.3 Candidate Pool (mine ≥10 from this workspace)

Use this table as a **seed list**, not a cap. Phase 1 reconnaissance must produce **≥10** viable tasks; draw from these and from deeper mining.

| # | Candidate slug | Source | Shape |
|---|----------------|--------|-------|
| 1 | `referral-threshold-lock` | PPL-702 + PRD + `on_boarding.service.ts` | Fix lock computation edge cases |
| 2 | `referral-self-attribution` | PRD + `processReferral()` | Block self-referral bypass |
| 3 | `referral-code-collision` | `ensureReferralCode()` + PPL-692 | Duplicate key retry / code generation |
| 4 | `referral-dedupe-codes` | `yt_live_chat` dedupe endpoint + PPL-692 | Data migration / dedupe script |
| 5 | `content-view-counter` | `user_content_views` + PRD | Fix dedup vs global counter increment |
| 6 | `mindmap-threshold-lock` | PRD + `computeThresholdLockState` | Mindmap-specific threshold boundary |
| 7 | `pdf-download-increment` | PRD + `incrementCount` | PdfDownload counter / lock transition |
| 8 | `yt-nudge-rate-limit` | `experiment-youtube-live-chat-nudge-bot.md` + PPL-1189 | Webhook / nudge pipeline |
| 9 | `yt-chat-oauth-refresh` | PPL-1189 + `yt_live_chat` module | Token refresh / expiry handling |
| 10 | `overlay-quiz-lifecycle` | `video_activity` quiz consumer | Quiz lifecycle event idempotency |
| 11 | `video-entity-sync-schedule` | `video_entity` sync consumer | Sync schedule / stale entity handling |
| 12 | `pyq-filter-constants` | `pyq` module + constants | PYQ filter / query edge cases |
| 13 | `ai-content-status-reader` | `ai_content_status_reader.service.ts` | Status polling / stale state |
| 14 | `resources-video-retry` | `resources` SQS consumer | Retry queue / dead-letter handling |
| 15 | `onboarding-cache-invalidate` | `on_boarding` + Redis cache decorators | Cache invalidation after referral |

Pick **≥10** non-overlapping rows (or better candidates found in Phase 1). Each row becomes one task slug unless two can be merged without duplicating scope.

---

## 7. Negative Prompting — Disqualifying Failures

**Stop and redesign** if any occur:

| Failure | Why it fails |
|---------|--------------|
| instruction.md >3 paragraphs | Violates concision rule |
| instruction.md contains "Step N" or shell commands | Solution leakage |
| Expected answer in `/app/docs` or `/app/data` | Anti-cheat failure |
| `COPY tests/` or `COPY solution/` in Dockerfile | Anti-cheat failure |
| Tests parse source code for strings | Behavioral test violation |
| Oracle does not pass | Task is broken, not hard |
| 100% frontier pass rate | Too easy — add edge cases |
| 0% oracle pass rate | Broken task |
| Task requires Android app or live PW infra | Not self-contained |
| Runtime `curl` to internet in solution or agent workflow | Network violation |
| Secrets in environment files | Security failure |
| Batch delivers <10 tasks | Failed run — return to Phase 1 and Phase 6 |
| Duplicate task scope in batch | Two tasks testing same module/bug — deduplicate |

---

## 8. Meta-Cognitive Self-Review (Final Gate)

Before submitting all tasks, answer these in your session output:

0. **Batch count:** Are there **≥10** oracle-passing tasks, each with `SOURCE.md`, listed in `BATCH_MANIFEST.md`?
1. **Source fidelity:** Does each task reflect real engineering from this workspace, not a generic puzzle?
2. **Payrool parity:** Does each task match exemplar quality in doc scatter, anti-cheat, and test depth?
3. **Instruction hygiene:** Could a frontier model pass by following `instruction.md` literally without exploration? (It should still need deep exploration.)
4. **Provenance completeness:** Could a reviewer audit `SOURCE.md` and agree the task is grounded?
5. **Harbor compliance:** Does every file match `project_instructions.md` exactly?

If any answer is "no" → iterate before delivery.

---

## 9. Delivery Format

When executing this meta-prompt, deliver **at least 10 tasks**:

```
Tasks/
├── BATCH_MANIFEST.md          ← REQUIRED: all ≥10 tasks, sources, oracle status
├── <task-slug-1>/
│   ├── instruction.md
│   ├── SOURCE.md
│   ├── task.toml
│   ├── environment/...
│   ├── solution/solve.sh
│   └── tests/...
├── <task-slug-2>/
│   └── ...
...
└── <task-slug-10>/            ← minimum; more is fine if distinct
    └── ...
```

### `BATCH_MANIFEST.md` template (required)

```markdown
# Task Batch Manifest

**Total tasks:** 10+ (list exact count)

| # | Slug | Category | Primary Source | Oracle | Notes |
|---|------|----------|----------------|--------|-------|
| 1 | ... | debugging | PPL-702 | PASS | ... |
| 2 | ... | ... | ... | PASS | ... |
...
| 10 | ... | ... | ... | PASS | ... |
```

---

## 10. Invocation Block (Copy-Paste to Start Agent)

When launching a new agent session, prepend:

```
You are executing TASK_CREATION_AGENT_PROMPT.md in /Users/ayushrai/Downloads/code-tasks.

Read in order:
1. TASK_CREATION_AGENT_PROMPT.md (this meta-prompt)
2. project_instructions.md
3. Tasks/payrool/ (full exemplar)
4. EXPLANATION.md (workspace index)

Then execute Phases 1–6. Create **at least 10** distinct, oracle-passing tasks from workspace sources.

Constraints:
- **Minimum 10 tasks** — fewer is a failed run; do not deliver partial batches
- Follow every rule in this meta-prompt and project_instructions.md
- Oracle must pass for each task before delivery
- Write SOURCE.md for each task
- Do not commit secrets
- Ensure diversity across categories, modules, and source types (see §6.1)

Report: Tasks/BATCH_MANIFEST.md (≥10 rows) + per-task oracle output for all tasks.
```

---

*Meta-prompt version: 1.1 — aligned with Project Zeta guide (`project_instructions.md`) and payrool exemplar. Minimum batch size: 10 tasks.*
