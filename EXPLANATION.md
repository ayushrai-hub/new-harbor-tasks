# Code-Tasks Workspace — Complete Guide

> **Last reviewed:** June 9, 2026  
> **Audience:** Engineers onboarding to the Pi Lens “Refer Friends (Hard Referral)” work

---

## Table of Contents

1. [What Is This Folder?](#1-what-is-this-folder)
2. [High-Level Picture](#2-high-level-picture)
3. [Folder Structure (Every File Explained)](#3-folder-structure-every-file-explained)
4. [The Product: Pi Lens](#4-the-product-pi-lens)
5. [The Feature: Hard Referral Program](#5-the-feature-hard-referral-program)
6. [End-to-End Workflow](#6-end-to-end-workflow)
7. [Backend Architecture (`pi-lens-backend`)](#7-backend-architecture-pi-lens-backend)
8. [Referral-Specific Backend Design](#8-referral-specific-backend-design)
9. [API Endpoints You Care About](#9-api-endpoints-you-care-about)
10. [Configuration & Environment Variables](#10-configuration--environment-variables)
11. [How to Run the Backend Locally](#11-how-to-run-the-backend-locally)
12. [Jira Tickets in This Workspace](#12-jira-tickets-in-this-workspace)
13. [What Is NOT in This Repo](#13-what-is-not-in-this-repo)
14. [Suggested Next Steps](#14-suggested-next-steps)

---

## 1. What Is This Folder?

`/code-tasks` is a **local working bundle** for Physics Wallah’s **Pi Lens** product. It is **not** a single monorepo with one `package.json` at the root. Instead, it contains:

| Piece | What it is |
|-------|------------|
| **`refer-friends-inside-pi-lens-hard-referral/`** | Product Requirements Document (PRD) for the “Refer Friends” hard-referral feature |
| **`pi-lens-backend/`** | The NestJS backend service that powers Pi Lens APIs (including referral logic) |
| **`PPL-*.json`** | Exported Jira issue payloads from Atlassian (tickets, epics, subtasks) |
| **`experiment-youtube-live-chat-nudge-bot.md`** | Separate PRD for a YouTube live-chat nudge bot experiment |
| **`.cursor/`** | Cursor IDE rules (OpenMemory integration for AI-assisted development) |
| **`openmemory.md`** | Project memory index (currently empty — meant to be populated over time) |

**In short:** This folder is your **task kit** — requirements docs + backend code + Jira exports — focused on building and understanding the **hard referral** growth feature inside Pi Lens.

---

## 2. High-Level Picture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Pi Lens Android App                             │
│  (NOT in this repo — separate mobile codebase)                          │
│                                                                         │
│  • PDF Bank          • Concept Lab (Simulations / Mindmaps)             │
│  • Refer Friends UI  • Overlay on YouTube videos                        │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTPS (userid header, referral codes)
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    pi-lens-backend (NestJS + Fastify)                   │
│                                                                         │
│  on_boarding module  ←── referral codes, counts, lock state             │
│  resources module    ←── PDF bank                                      │
│  concept_lab module  ←── simulations & mindmaps                        │
│  overlay / ai_content / video_* / pyq / yt_live_chat …                 │
└───────┬─────────────────┬──────────────────┬──────────────────────────┘
        │                 │                  │
        ▼                 ▼                  ▼
   MongoDB            Redis cache         Kafka / SQS
   (on_boarding,      (TTL caches,        (async video
    user_content_       distributed         processing,
    views, etc.)        locks)              AI content, etc.)
```

The **hard referral** feature lives primarily in the **`on_boarding`** module on the backend, with usage tracking tied to **`user_content_views`** and config-driven thresholds.

---

## 3. Folder Structure (Every File Explained)

### Root level

| Path | Type | Purpose |
|------|------|---------|
| `refer-friends-inside-pi-lens-hard-referral/` | PRD folder | Full product spec for hard referral |
| `refer-friends-inside-pi-lens-hard-referral/refer-friends-inside-pi-lens-hard-referral.md` | Markdown PRD | Problem statement, user stories, analytics events, Figma link |
| `refer-friends-inside-pi-lens-hard-referral/attachments/` | Images | UI mockups referenced in the PRD (Zomato-style referral examples, Pi Lens designs) |
| `pi-lens-backend/` | NestJS app | Main backend service (~340+ source files) |
| `pi-lens-backend.zip` | Archive | Zip copy of backend (likely same as folder) |
| `refer-friends-inside-pi-lens-hard-referral.zip` | Archive | Zip copy of PRD |
| `PPL-692.json` | Jira export | Epic **PPL-693** tree — full “Invite Friends (Hard Referral)” story breakdown (large file, ~674KB) |
| `PPL-702.json` | Jira export | Task **PPL-702** — “BE - Invite Friends - Refer and Earn” (backend work, status: Done) |
| `PPL-1087.json` | Jira export | “Experiment: YouTube Live Chat Bot” under TechOps epic |
| `PPL-1189.json` | Jira export | “BE: YT CHAT BOT” implementation task |
| `experiment-youtube-live-chat-nudge-bot.md` | PRD | YouTube live-chat nudge bot experiment (separate from referral) |
| `experiment-youtube-live-chat-nudge-bot.zip` | Archive | Zip of experiment doc |
| `.cursor/rules/openmemory.mdc` | Cursor rule | Memory-first development workflow for AI assistants |
| `openmemory.md` | Index | Living project guide (empty placeholder) |
| `.gitignore` | Config | Ignores OpenMemory cursor rule from git |

### `pi-lens-backend/` — key directories

| Path | Purpose |
|------|---------|
| `src/main.ts` | App bootstrap: Fastify, global prefix `pi-lens-service`, Swagger at `/api`, port from config |
| `src/app.module.ts` | Root module — wires all feature modules |
| `src/core/` | Global config, logging, shared infrastructure |
| `src/config/env.config.ts` | Environment-specific configuration (local vs deployed) |
| `src/common/` | Shared utilities: cache, Kafka, SQS, filters, interceptors, internal API clients |
| `src/modules/on_boarding/` | **User onboarding + referral system** (core for this task) |
| `src/modules/user_content_views/` | Tracks per-item simulation/mindmap views (dedupes repeat views) |
| `src/modules/resources/` | PDF bank, video resources, admin APIs |
| `src/modules/concept_lab/` | Simulations & mindmaps content |
| `src/modules/overlay/` | In-video overlay (quiz, flashcards, nudges) |
| `src/modules/ai_content/` | AI-generated overlay & concept lab content pipeline |
| `src/modules/video_entity/` | Video metadata entities, Kafka consumers |
| `src/modules/video_activity/` | User video activity tracking |
| `src/modules/video_audit/` | Video audit events |
| `src/modules/pyq/` | Previous Year Questions (PYQ) feature |
| `src/modules/yt_live_chat/` | YouTube live chat OAuth, webhooks, nudge bot |
| `src/modules/youtube_video_info/` | YouTube video info processing |
| `script/` | Standalone Node scripts (e.g. YouTube nudge message inserter) |
| `swagger.json` | Generated/exported OpenAPI spec |
| `package.json` | Dependencies, scripts, Jest config (90% coverage thresholds) |
| `.env.example` | Template for local environment variables |
| `sonar-project.properties` | SonarQube static analysis config |

### File types you'll see

| Extension | Meaning |
|-----------|---------|
| `*.ts` | TypeScript source |
| `*.spec.ts` | Jest unit tests |
| `*.module.ts` | NestJS module definition |
| `*.controller.ts` | HTTP route handlers |
| `*.service.ts` | Business logic |
| `*.schema.ts` | MongoDB/Mongoose schema |
| `*.dto.ts` | Request/response validation objects |
| `*.consumer.ts` | Kafka/SQS message consumers |
| `*.json` | Config, Jira exports, Swagger |

---

## 4. The Product: Pi Lens

**Pi Lens** is a Physics Wallah study companion app (Android overlay) that sits on top of YouTube study videos. It provides:

- **Notes, PYQs, Quizzes** extracted from videos
- **PDF Bank** — 3000+ downloadable PDFs (notes, PYQs, past papers)
- **Concept Lab** — Simulations, mindmaps, flashcards
- **Overlay** — Interactive elements while watching videos

**Target exams:** JEE, NEET, Class 9th & 10th.

This workspace’s backend (`pi-lens-service`) is the API layer the Android app calls.

---

## 5. The Feature: Hard Referral Program

### Problem (before)

Pi Lens had a **soft referral** for PDF Bank:

- User gets 5 free PDF downloads
- After that, “Invite Friends” opens WhatsApp
- **No tracking** — unlock happened even if user never actually shared

### Solution (now — Hard Referral)

A **strict, tracked referral program**:

1. Each user gets a **unique referral code + link**
2. User must get **3 friends** to sign up/sign in via that link
3. Until then, features lock after free quotas are exhausted:
   - **PDF Bank:** 5 unique PDF downloads (configurable)
   - **Simulations:** 3 unique simulation plays (configurable)
   - **Mindmaps:** 3 unique mindmap plays (configurable)
4. **Self-referral is blocked**
5. **Existing users** who already unlocked PDF Bank stay unlocked
6. Renamed UI: “Invite friends” → **“Refer friends”**

### Terminology

| Term | Meaning |
|------|---------|
| **Referrer** | User who shares their referral link |
| **Referee** | Friend who clicks the link and signs up/signs in |
| **Threshold** | Free usage limit before lock (e.g. 5 PDFs) |
| **Lock state** | Whether PDF Bank / Simulations / Mindmaps are blocked |

### Chosen locking approach

Separate counters per surface (not a unified credit system):

- X PDF downloads → PDF Bank locks
- Y simulation views → Simulations lock
- Z mindmap views → Mindmaps lock

All unlock together once referral quota (3 friends) is met.

---

## 6. End-to-End Workflow

### A. New user onboarding

```
User opens Pi Lens → completes onboarding (class, exam, board)
        │
        ▼
POST /pi-lens-service/on-boarding
        │
        ├── Creates `on_boarding` document in MongoDB
        ├── Generates unique referralCode (if missing)
        └── If referralCode in request → processReferral() credits referrer
```

### B. Using PDF Bank (free tier)

```
User browses PDFs freely (viewing is unlimited)
        │
        ▼
User downloads a NEW unique PDF
        │
        ▼
PUT /pi-lens-service/on-boarding/increment/PdfDownload
        │
        ├── pdfDownloadCount += 1
        └── thresholdLockState.pdfBankLocked = true when count >= 5
        │
        ▼
App shows "Refer Friends" modal — user cannot download/view more until referred or unlocked
```

### C. Using Concept Lab (free tier)

```
User plays first simulation/mindmap → free taste (counter not shown yet)
        │
        ▼
User plays NEW simulation/mindmap
        │
        ▼
PUT /pi-lens-service/on-boarding/increment/SimulationView  (or MindmapView)
   Body: { typeId: "<contentId>", isFirstTimeItem: true/false }
        │
        ├── user_content_views tracks per-item viewCount
        ├── Only FIRST view of each item increments the global counter
        └── Locks when simulationViewCount >= 3 or mindmapViewCount >= 3
```

### D. Referring friends

```
Referrer taps "Refer your friends"
        │
        ▼
WhatsApp opens with preloaded message + unique link
   (utm_source varies: account_tab, home, pdf_bank, simulation, mindmap)
        │
        ▼
Referee clicks link → Play Store / deep link → Pi Lens app
        │
        ▼
Referee signs up OR signs in (existing users count too!)
        │
        ▼
App passes referralCode to backend on GET/POST onboarding
        │
        ▼
processReferral():
   • Find referrer by referralCode
   • Reject if self-referral
   • Add referee to referredUsers (deduped)
   • referralCount += 1
        │
        ▼
When referralCount >= 3 → thresholdLockState all false → full unlock
```

### E. Checking state (app polls this)

```
GET /pi-lens-service/on-boarding/share-count
        │
        Returns:
   • Current counts vs limits
   • referralData (code, count, referred user IDs)
   • thresholdLockState { pdfBankLocked, simulationsLocked, mindmapsLocked }
   • mindmapFreeItems / simulationFreeItems (first 3 viewed — for UI)
```

---

## 7. Backend Architecture (`pi-lens-backend`)

### Tech stack

| Layer | Technology |
|-------|------------|
| Framework | NestJS 11 |
| HTTP server | Fastify (not Express) |
| Database | MongoDB via `@pw/mongo` |
| Cache | Redis via `@pw/redis` |
| Messaging | Kafka (Confluent + in-house), AWS SQS |
| Feature flags | Unleash (`@pw/unleash-lib`) |
| Observability | New Relic, Elastic APM, Pino logging |
| API docs | Swagger at `/api` |
| Tests | Jest (90% line coverage required) |
| Node version | **>= 24.0.0** |

### Global HTTP prefix

All routes are under: **`/pi-lens-service/`**

Exceptions (no prefix): `/v1/admin/*`, `/internal/on-boarding/deactivate/*`, `/internal/yt-chat/*`

### Module map (what each does)

| Module | Responsibility |
|--------|----------------|
| `on_boarding` | User profile selections, share/download counts, **referral codes & attribution**, lock state |
| `user_content_views` | Per-item view tracking for simulations/mindmaps |
| `resources` | PDF bank, resource listings, downloads, admin uploads |
| `concept_lab` | Simulation & mindmap content per video |
| `overlay` | Quiz/flashcard overlay config & user state |
| `ai_content` | AI content generation status, triggers, Kafka consumer |
| `video_entity` | Core video entity CRUD, sync schedules |
| `video_activity` | Watch history, quiz lifecycle |
| `video_audit` | Audit trail for video processing |
| `pyq` | Previous year questions |
| `yt_live_chat` | YouTube OAuth, live chat webhooks, nudge bot, referral dedupe admin endpoint |
| `youtube_video_info` | YouTube metadata pipeline |

### Cross-cutting infrastructure (`src/common/`)

- **Cache decorators** (`@UseCache`, `@UseLock`) — Redis caching with TTL
- **Kafka producers/consumers** — async video & AI pipelines
- **SQS consumers** — video retry queue
- **Internal API module** — calls to QBG, batches, student-engagement-core
- **HTTP exception filter + response interceptor** — uniform API responses
- **Headers** — requests expect `userid` (Mongo ObjectId) in headers via `@CustomHeaders()`

---

## 8. Referral-Specific Backend Design

### MongoDB schema: `on_boarding` collection

Key fields on each user document:

```typescript
{
  userId: ObjectId,
  classes, exams, board, boards, ...   // onboarding selections
  shareCount: number,                   // legacy soft-referral counter
  downloadCount: number,
  pdfDownloadCount: number,             // unique PDF downloads
  simulationViewCount: number,          // unique simulation plays
  mindmapViewCount: number,             // unique mindmap plays
  referralData: {
    referralCode: string,               // unique index
    referralCount: number,
    referredUsers: ObjectId[]           // deduped list of referees
  },
  firstTimeItems: [{ type, typeId }],   // tracks first-time concept lab items
  status: 'ACTIVE' | 'INACTIVE'
}
```

### Lock logic (`computeThresholdLockState`)

```
IF referralCount >= REQUIRED_REFERRAL_COUNT (default 3):
   → ALL unlocked (pdfBankLocked, simulationsLocked, mindmapsLocked = false)

ELSE:
   pdfBankLocked      = pdfDownloadCount >= DOWNLOAD_THRESHOLD_COUNT (default 5)
   simulationsLocked  = simulationViewCount >= SIMULATION_VIEW_THRESHOLD (default 3)
   mindmapsLocked     = mindmapViewCount >= MINDMAP_VIEW_THRESHOLD (default 3)
```

### Referral code generation (`ensureReferralCode`)

- Generated on first onboarding fetch/create if missing
- Retries up to 5 times on duplicate key collision
- Stored with unique MongoDB index on `referralData.referralCode`

### Referral attribution (`processReferral`)

Rules implemented in code:

1. Trim and ignore empty codes
2. Find active referrer by code
3. **Reject self-referral** (referrer.userId === referee userId)
4. Use `$setUnion` so same referee only counts once per referrer
5. Increment `referralCount` only for new referees
6. Invalidate Redis cache for referrer

### Increment deduplication

For simulations/mindmaps:

- `user_content_views` collection stores `{ userId, typeId, type, viewCount }`
- If `viewCount > 1` for same item → **skip** incrementing global counter
- Matches PRD: “watching same simulation again does not decrease counter”

For PDFs:

- `PdfDownload` increment type bumps `pdfDownloadCount`
- Uniqueness of PDFs is expected to be enforced by the client calling increment only once per PDF (or via separate logic in resources module)

### Admin/maintenance endpoint

```
POST /internal/yt-chat/dedupe-referral-codes
```

Migration utility to find duplicate referral codes, reassign new codes, and recreate unique index.

---

## 9. API Endpoints You Care About

Base URL locally: `http://localhost:4000/pi-lens-service`

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/on-boarding` | Create onboarding; accepts optional `referralCode` |
| `GET` | `/on-boarding` | Get onboarding + lock state; query `?referralCode=` processes referral |
| `PUT` | `/on-boarding/:id` | Update onboarding selections |
| `GET` | `/on-boarding/share-count` | **Main endpoint for referral UI** — counts, limits, lock flags |
| `PUT` | `/on-boarding/increment/:type` | Increment Share / Download / PdfDownload / SimulationView / MindmapView |
| `GET` | `/on-boarding/config` | Enum configs for frontend (classes, exams, boards) |
| `DELETE` | `/on-boarding/deactivate` | Deactivate user onboarding |

**Required header:** `userid` — MongoDB ObjectId of the authenticated user.

**Swagger UI:** `http://localhost:4000/api`

---

## 10. Configuration & Environment Variables

Copy `.env.example` → `.env` in `pi-lens-backend/`.

### Referral-related variables

| Variable | Default in `.env.example` | Meaning |
|----------|---------------------------|---------|
| `REQUIRED_REFERRAL_COUNT` | `3` | Friends needed to unlock everything |
| `DOWNLOAD_THRESHOLD_COUNT` | `5` | Free unique PDF downloads before lock |
| `SIMULATION_VIEW_THRESHOLD_COUNT` | `5` in example, `3` hardcoded in non-local env | Free simulation plays |
| `MINDMAP_VIEW_THRESHOLD_COUNT` | `5` in example, `3` hardcoded in non-local env | Free mindmap plays |
| `REQUIRED_SHARE_COUNT` | `5` | Legacy soft-referral share count (still exposed in API) |

### Infrastructure variables (minimum for local dev)

| Variable | Purpose |
|----------|---------|
| `NODE_ENV=local` | Uses local config block (port 4000, stage Mongo URI defaults) |
| `PWMONGO_PI_LENS_DB_URI` | MongoDB connection string |
| `REDIS_URI` / cluster settings | Redis for caching |
| `KAFKA_*` | Kafka brokers (needed if consumers enabled) |
| `PORT` | HTTP port (3000 in prod, 4000 when `NODE_ENV=local`) |

> **Note:** `env.config.ts` contains hardcoded stage credentials for local development. Treat as sensitive; do not commit real secrets.

---

## 11. How to Run the Backend Locally

### Prerequisites

- **Node.js >= 24** (you have v25.9.0 ✓)
- **npm** (project uses npm, not yarn — `yarn:install` script explicitly blocks yarn)
- Access to **MongoDB** and **Redis** (stage URIs in `.env.example` or local instances)

### Steps

```bash
cd pi-lens-backend

# 1. Install dependencies
npm install

# 2. Create environment file
cp .env.example .env
# Edit .env as needed (Mongo URI, Redis, etc.)

# 3. Start in local watch mode (port 4000, pretty logs)
npm run start:local

# Alternative commands:
# npm run start:dev      # nest watch without pino-pretty
# npm run start:debug    # with debugger on 0.0.0.0:9229
# npm run build          # compile TypeScript
# npm test               # run Jest unit tests
# npm run test:cov       # coverage report (must meet 90% thresholds)
```

### Verify it's running

1. Open `http://localhost:4000/api` — Swagger UI
2. Hit health/deep-health endpoints if configured
3. Test share-count (needs valid `userid` header):

```bash
curl -H "userid: <valid-mongo-object-id>" \
  http://localhost:4000/pi-lens-service/on-boarding/share-count
```

### Standalone script (unrelated to referral)

```bash
npm run nudge:insert-script
# Runs script/yt-live-chat-periodic-insert.js for YouTube live chat experiment
```

---

## 12. Jira Tickets in This Workspace

| File | Key | Summary | Status (from export) |
|------|-----|---------|----------------------|
| `PPL-692.json` | PPL-692 | Refer Friends - Hard Referral (parent story) | Epic PPL-693: In Progress |
| `PPL-692.json` (children) | RF-001…RF-022+ | UI/UX subtasks: entry points, WhatsApp flow, progress bar, attribution | Mix of active & duplicates marked REMOVED |
| `PPL-702.json` | PPL-702 | BE - Invite Friends - Refer and Earn | **Done** (Closed) |
| `PPL-1087.json` | PPL-1087 | Experiment: YouTube Live Chat Bot | Separate experiment |
| `PPL-1189.json` | PPL-1189 | BE: YT CHAT BOT | Backend for chat bot |

The JSON files are **read-only snapshots** — use them to understand ticket hierarchy, assignees, and links without logging into Jira.

---

## 13. What Is NOT in This Repo

| Missing piece | Where it likely lives |
|---------------|----------------------|
| **Android Pi Lens app** | Separate mobile repo (handles UI, WhatsApp intent, deep links, modals) |
| **Frontend / Dweb Chrome extension** | PRD says Android overlay only for this epic |
| **AppsFlyer / OneLink config** | Referral links marked “One Link to be updated” in PRD |
| **Analytics pipeline** | Events defined in PRD → implemented in app + analytics service |
| **Figma designs** | [Figma link in PRD](https://www.figma.com/design/4RRbWPIKY4lIN8y3ApDpE6/Pi-Lens?node-id=19679-9782) |

---

## 14. Suggested Next Steps

### If you are implementing backend changes

1. Read `refer-friends-inside-pi-lens-hard-referral/refer-friends-inside-pi-lens-hard-referral.md` end-to-end
2. Study `on_boarding.service.ts` — especially `getShareCount`, `incrementCount`, `processReferral`, `computeThresholdLockState`
3. Run `npm run test:local` in `pi-lens-backend` and focus on `on_boarding.service.spec.ts`
4. Align threshold env vars between `.env.example`, `env.config.ts`, and PRD (note: simulation/mindmap defaults differ between local and prod config)
5. Use Swagger at `/api` to manually test flows with a test `userid`

### If you are implementing Android / frontend

1. Use `GET /on-boarding/share-count` as the source of truth for counters and lock modals
2. Call `PUT /on-boarding/increment/:type` after each qualifying action
3. Pass `referralCode` on signup/signin via `GET` or `POST /on-boarding`
4. Implement analytics events from PRD section “Analytics”
5. Wire WhatsApp share with correct `utm_source` per entry point

### If you are QA / reviewing

1. Cross-check PRD user stories (RF-001 through RF-022) against `PPL-692.json` subtasks
2. Verify edge cases: self-referral, existing user sign-in via link, dual-referrer credit, backward compat for already-unlocked users
3. Confirm config-driven thresholds can only increase (per PRD note on referral count)

### Open questions from PRD (still TBD)

- Final OneLink / AppsFlyer URL structure
- Dashboard metrics (marked “TBD by Anand”)
- Whether additional `pi_lens_signup_success` source values are needed beyond those listed

---

## Quick Reference: Mental Model

```
Free usage ──► Threshold hit ──► Feature LOCKED ──► Refer 3 friends ──► ALL UNLOCKED
     │                │                                    │
     │                └── App shows Refer Friends modal   │
     │                                                    │
     └── Viewing PDFs is free; downloads count            └── Tracked via referralCode on sign-in
```

**Backend source of truth:** `on_boarding` document + `GET /share-count` response.

**Product source of truth:** `refer-friends-inside-pi-lens-hard-referral.md` PRD.

---

*This document was generated from workspace analysis. Update it as the codebase and PRD evolve.*
