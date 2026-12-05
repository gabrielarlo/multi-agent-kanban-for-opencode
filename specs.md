# Project specs — agent onboarding

Read this first. It tells you what this project IS and how to work in it without drifting.

## 1. What this project is

Kanban monitor that tests a 4-agent workflow (Planner → Challenger → Editor → Reviewer) across 6 columns: Backlog → Planned → Challenged → In Progress → Review → Done. No production app. Value is in handoffs and board state. Keep changes small, observable, reversible.

- UI: Vue 3 + Vite + Tailwind + TailAdmin in `monitor-tailadmin/`, built to root `index.html` + `assets/*`, served by `server.py` on `:8080` (Docker Compose). No `board.html` — it returns 410.
- Source of truth: `kanban/*.md` task cards + `kanban/board.json` (derived via `scripts/sync-board.py`). Never edit `board.json` directly.
- Registry: `projects.json` (1 directory = 1 project). `?project=<id>` scopes all API calls. `kanban/` auto-creates on first view.

## 2. How to work here (rules)

- **Specs-first:** read this file before planning/implementing. Then check `openspec/` if present. Record `Specs read:` line in the card.
- **One goal, one task.** Don't split. Don't create worktrees. Don't commit unless asked.
- **Mobile-first gate** for any UI change: 390px `scrollWidth === clientWidth`, cards on mobile, 44px touch targets, `w-full sm:w-auto`. Verify at 390×844 and 1200×900.
- **Verification before success:** every implementation cites command + observed result (exit code + relevant output). No citation = unverified.
- **Ship checklist:** `sw.js` CACHE bump → `docker compose up --build -d` → `curl -w '%{http_code}'` 200 + grep served bytes → hard-refresh.
- **Reuse first:** check existing components/patterns before adding new ones. Match house sizing (`min-h-[24px] min-w-[32px]` icon buttons, `min-h-[44px]` actions).

## 3. Where things live

| Area | Files |
|------|-------|
| Server/API | `server.py` — handles `POST /api/tasks`, `/trigger`, `/steer`, `/answers`, `/edit`, `/archive`, `/sync`, `DELETE /api/tasks/<id>`, `GET /api/tasks/search` |
| Board sync | `scripts/sync-board.py` parses cards → `board.json` |
| Queue/sweep | `scripts/kanban-sweep` + `run-kanban-sweep.py` (LaunchAgent every 30s, FIFO per project+agent, fcntl lock, 3 retries) |
| Domain | `tickets.py` (TicketStore + FTS5 + archivable/deletable gates), `accounts.py` (demo) |
| UI | `monitor-tailadmin/src/views/Board.vue`, `src/components/TaskModal.vue`, `sw.js`, `manifest.webmanifest` |
| Tasks | `kanban/T-######-slug.md` + `kanban/DONE.md` + `kanban/board.json` |

## 4. Task card contract

```
# T-###### — Title
- State: Backlog | Planned | Challenged | In Progress | Review | Done
- Type: FEAT | BUG | SPIKE | (empty = needs triage)
- Trigger: kanban-planner | kanban-challenger | kanban-editor | kanban-reviewer | (empty)
- Goal: one sentence
- Acceptance criteria: - [ ] ...
- Agent error: {"agent":"...","kind":"exit N|timeout","message":"...","at":"...","rateLimited":bool,"retryAt":...} (cleared on success)
- Plan / Challenger verdict / Implementation notes / Review findings / Done
```

ID is 6-digit (`T-000000`), next = max(ids in `kanban/*.md` + `DONE.md`)+1, `O_CREAT|O_EXCL` loop. Empty AC → `TBD`.

## 5. What you can do (and gates)

- **Create** any state; **Edit** only Backlog (`409` else, `400` no title); **Delete** only non-Done (`409` for Done); **Archive/Sync** only Done (`409` else). Sync upserts compact entry here (see §7) and auto-archives.
- **Steer** only Planned (`POST /api/tasks/<id>/steer` + auto-triggers challenger); **Answers** via `/answers` → planner.
- **Triage:** Planner-only, Laya first (`>=0.60`) then Jev fallback, badge on card.
- **Search:** `GET /api/tasks/search?q=...` — FTS5 `MATCH` + `bm25`, not LIKE.

## 6. UI patterns to follow

- Live agent panel (polls 5s), preview modal (eye icon, `max-h-[70vh]` body scroll), cancel × on active triggers, global toaster on Done transition (project name, 5s auto-dismiss, max 4 stacked, 44px dismiss), dark mode via cookie `color-scheme` (`Path=/; SameSite=Lax`, system `prefers-color-scheme` fallback, boot script prevents flash), archived filter, toaster/sound/terms.

## 7. Implemented features (updated by sync)

Synced Done tickets add a compact entry below. Each entry is the feature as it exists now — not the execution history.

## Spec: Toaster (T-000120)
- Intent: Change auto-dismiss to 10s
- Capabilities (what the project now has):
  - auto-dismiss 10s
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000120

## Spec: Search input clear text button (T-000116)
- Type: FEAT
- Intent: add clear text icon button on ticket search input
- Capabilities (what the project now has):
  - A clear (x) icon button appears for each in-scope search input when it has text, and is hidden when empty.
  - Clicking clear resets the input value and resets the associated results/filter to the default unfiltered state (board ticket search: clears query, results, searching state, persisted search key, refocuses input; model filter: clears filter text, shows full model list, refocuses input).
  - Board page (`monitor-tailadmin/src/views/Board.vue`): ticket search input (`#search-input`) keeps working clear behavior; model filter input (`#model-search`) gains the same clear-button pattern.
  - Projects page (`monitor-tailadmin/src/views/Projects.vue`): no search input exists today. If no project search input is added in this task, this AC is satisfied by confirming no search input is present; if a search input exists by implementation time, it must use the same clear-button pattern.
  - Scope-matched check evidence recorded: browser verification (browser MCP first, else Playwright) at 390x844 and 1200x900 showing clear appears only when text present, click clears and resets results/filter, no horizontal scroll (`scrollWidth === clientWidth`), and command/output cited.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000116

