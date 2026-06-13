# code-tasks — OpenMemory Guide

## Overview

Workspace bundle for Pi Lens "Hard Referral" engineering work plus Project Zeta Harbor benchmark tasks. Contains PRD docs, Jira exports, `pi-lens-backend` NestJS service, and `Tasks/` Harbor task definitions.

## Architecture

- **Source material:** `pi-lens-backend/`, `refer-friends-inside-pi-lens-hard-referral/`, `PPL-*.json`, `experiment-youtube-live-chat-nudge-bot.md`
- **Task harness:** Harbor (terminal-bench style) with 5-component layout per task
- **Exemplar:** `Tasks/payrool/` (Go payroll reconciler)
- **Batch (10 tasks):** Python reconcilers derived from Pi Lens domains — see `Tasks/BATCH_MANIFEST.md`

## User Defined Namespaces

- [Leave blank - user populates]

## Components

### Tasks/payrool
Gold-standard Harbor task: Go payroll engine with scattered docs, anti-cheat tests, oracle solution.

### Tasks/* (batch of 10)
Generated via `tools/generate_batch_tasks.py`. Each task:
- `instruction.md`, `task.toml`, `SOURCE.md`
- `environment/` — Dockerfile + `/app` Python reconciler + docs + data
- `solution/solve.sh` — patches `engine.py`, runs reconciler
- `tests/test.sh` + `test_outputs.py` — behavioral verification

Slugs: referral-threshold-lock, referral-self-attribution, referral-code-collision, referral-dedupe-codes, content-view-counter, mindmap-threshold-lock, pdf-download-increment, yt-nudge-rate-limit, yt-chat-dedupe-window, overlay-quiz-lifecycle

## Patterns

- **Doc scatter:** Rules split across `/app/docs/*.md`; agent must read all
- **Compiles-but-wrong:** Python builds; bugs are semantic
- **Anti-cheat:** input digest, idempotency, alt fixture (content-view-counter)
- **Validation:** `tools/validate_tasks.py` runs solution + pytest locally

## References

- `TASK_CREATION_AGENT_PROMPT.md` — meta-prompt for batch creation
- `project_instructions.md` — Project Zeta / Harbor binding rules
- `EXPLANATION.md` — workspace map
