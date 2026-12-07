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

ID is `<PREFIX>-NNNNNN` (6-digit, default prefix `T`, e.g. `T-000000`), next = max(ids for that prefix in `kanban/*.md` + `DONE.md`)+1, `O_CREAT|O_EXCL` loop. Each prefix has its own sequence: changing the prefix starts the new prefix at 0 (last `T-000100`, prefix `CAN` → `CAN-000000`). The prefix is configurable via `kanban/settings.json` `ticketPrefix` (`GET`/`POST /api/settings`, 1-16 chars, letter-first, uppercased; default `T`). Existing tickets keep their IDs. Empty AC → `TBD`.

## 5. What you can do (and gates)

- **Create** any state; **Edit** only Backlog (`409` else, `400` no title); **Delete** only non-Done (`409` for Done); **Archive/Sync** only Done (`409` else). Sync upserts compact entry here (see §7) and auto-archives.
- **Steer** only Planned (`POST /api/tasks/<id>/steer` + auto-triggers challenger); **Answers** via `/answers` → planner.
- **Triage:** Planner-only, Laya first (`>=0.60`) then Jev fallback, badge on card.
- **Search:** `GET /api/tasks/search?q=...` — FTS5 `MATCH` + `bm25`, not LIKE.

## 6. UI patterns to follow

- Live agent panel (polls 5s), preview modal (eye icon, `max-h-[70vh]` body scroll), cancel × on active triggers, global toaster on Done transition (project name, configurable auto-dismiss (default 20s), max 4 stacked, 44px dismiss), dark mode via cookie `color-scheme` (`Path=/; SameSite=Lax`, system `prefers-color-scheme` fallback, boot script prevents flash), archived filter, toaster/sound/terms.

## 7. Implemented features (updated by sync)

Synced Done tickets add a compact entry below. Each entry is the feature as it exists now — not the execution history.

## Spec: Toaster (T-000120)
- Intent: Change auto-dismiss to 10s
- Capabilities (what the project now has):
  - Configurable auto-dismiss duration (default 20s; presets 5s/10s/20s/30s/60s) controlled from Settings. New toasts use the selected duration for timeout and countdown bar; in-flight toasts keep their original timer. (Historical: 5s/10s/20s intent notes preserved.)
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

## Spec: Adding new project is not working (T-000118)
- Intent: new project should be added
- Capabilities (what the project now has):
  - can select directory as project even empty dir
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000118

## Spec: Make the toaster auto dismissed after 20s (T-000119)
- Type: FEAT
- Intent: make the toaster auto dismissed after 20s
- Capabilities (what the project now has):
  - When a Done-transition toast is shown, it auto-dismisses after 20 seconds (not 5 seconds).
  - Manual dismiss (X button) still works before the 20s timeout.
  - Toast stacking/max-4 behavior and Done-transition trigger remain unchanged.
  - `specs.md` reflects the 20s auto-dismiss duration.
  - No horizontal scroll at 390x844 and 1200x900; toast UI unchanged except dismiss timing.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000119

## Spec: Add helper/legend modal like what is sync feature (T-000120)
- Type: FEAT
- Intent: Add helper/legend modal like what is sync feature
- Capabilities (what the project now has):
  - A "?" help/legend icon button is visible in the board header (44px min touch target, aria-label, tooltip) and opens a helper/legend modal on click.
  - Modal uses the same overlay/dialog pattern as the existing Sync Specs modal (fixed inset overlay, centered dialog, `role="dialog"`, `aria-modal="true"`, aria-label, close button, Escape/overlay close if consistent with existing modals).
  - Modal body explains the board legend: column states (Backlog->Planned->Challenged->In Progress->Review->Done), key card actions (Queue/Cancel, Steer, Edit, Preview, Sync specs & archive, Archive, Delete) and agent status meaning (idle/working). Content is concise and scannable.
  - Modal is mobile-first: no horizontal scroll at 390px width, body scrollable if content overflows (`max-h` + `overflow-y-auto`), viewport-bounded.
  - No regressions to existing modals (Sync, Archive, Preview, Steer/Edit flows); existing tests still pass.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000120

## Spec: Add shrinking countdown bar to toaster (T-000123)
- Type: FEAT
- Intent: add shrinking progress bar on toaster as a countdown before it dismissed
- Capabilities (what the project now has):
  - Each "Done" toast shows a visible progress bar that shrinks from full to empty over the toast lifetime (TOAST_MS = 20000ms) as a countdown before auto-dismiss.
  - The progress bar is purely visual/countdown (aria-hidden), does not block interaction, and the existing dismiss button and auto-dismiss timer still work unchanged.
  - The toast card clips the bar to its rounded corners (no overflow) and the bar is legible in both light and dark themes.
  - Motion respects prefers-reduced-motion: when reduced motion is requested, the bar does not animate (static or hidden countdown motion) while the toast still auto-dismisses after TOAST_MS.
  - Implementation is limited to the existing toast in monitor-tailadmin/src/views/Board.vue (no new dependency, no backend change).
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000123

## Spec: Settings modal with toaster dismiss duration (T-000124)
- Type: FEAT
- Intent: Add settings model that can be triggered from the header. The initial settings will be the control on how long the toaster is dismissed.
- Capabilities (what the project now has):
  - A Settings button (gear icon, matching existing header icon-button style: min 44x44, border, focus ring) is visible in the board header and opens a Settings modal/dialog on click.
  - The Settings modal is accessible: `role="dialog"`, `aria-modal="true"`, labeled, closes via close (X) button, backdrop click, and Escape; focusable controls have 44px min targets.
  - Modal contains a "Toaster dismiss duration" control (labeled) with preset options including 20s (current default) and other sensible values (e.g. 5s, 10s, 20s, 30s, 60s); default is 20s when no setting is stored.
  - Changing the duration persists the setting client-side (localStorage) and is applied to newly created toasts (auto-dismiss timeout and countdown bar duration use the selected value). Existing already-scheduled toasts keep their original timer (documented behavior).
  - Toast auto-dismiss and shrinking countdown bar still work: after the configured duration the toast dismisses; manual X dismiss still works; max-4 stacking and Done/question toast triggers unchanged.
  - `specs.md` toaster spec updated to reflect configurable dismiss duration (default 20s) instead of hardcoded 20s-only wording.
  - No horizontal scroll at 390x844 and 1200x900; settings modal content fits mobile (no overflow) and controls are usable at phone width.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000124

## Spec: Toaster tester in Settings modal (T-000127)
- Type: FEAT
- Intent: Add a manual "Test toaster" action in the Settings modal so a user can trigger a sample toast notification.
- Capabilities (what the project now has):
  - Settings modal includes a clearly labeled "Test toaster" button (`type="button"`, full-width, min 44px touch target, visible focus ring) that triggers a sample toast notification.
  - The test toast is emitted via the existing `pushToast` path with a synthetic payload (`toaster-test` / "Sample notification", label "Test"), so it uses the current configured toaster dismiss duration (countdown bar + auto-dismiss timeout), plays the existing notify sound, respects max-4 stacking, and can be dismissed manually with the existing X control.
  - Clicking the synthetic test toast is a safe no-op when no matching task exists (`openToastTicket` only selects found tasks).
  - The action is keyboard accessible, matches existing secondary settings control styling, and adds no new dependency.
  - Existing toaster triggers (Done transition, new agent question) and settings persistence (`kanban-settings` / `toastDismissMs`) remain unchanged.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000127

## Spec: Add toaster tester to Settings modal (T-000127)
- Type: FEAT
- Intent: Add Toaster Tester on the Settings modal
- Capabilities (what the project now has):
  - Settings modal includes a clearly labeled "Test toaster" action (button, `type="button"`, min 44px touch target, visible focus ring) that triggers a sample toast notification.
  - The test toast uses the current configured toaster dismiss duration (countdown bar animation + auto-dismiss timeout) and can be dismissed manually with the existing X control; existing toast stacking/max-4 behavior remains intact.
  - The test action is keyboard accessible, matches existing settings modal control styling, and adds no new dependency.
  - Existing toaster triggers (Done transition, new agent question) and settings persistence (`kanban-settings` / `toastDismissMs`) remain unchanged.
  - `specs.md` updated with a T-000127 spec note for the toaster tester capability.
  - No horizontal scroll at 390x844 and 1200x900; settings modal remains mobile-fit.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000127

## Spec: Toast on successful settings save (T-000128)
- Type: FEAT
- Intent: Add toaster when the settings were successfully changed from the settings modal.
- Capabilities (what the project now has):
  - Changing Toaster dismiss duration in Settings modal saves successfully and shows a success toast (e.g. "Toaster duration saved"/"Settings saved").
  - Clicking "Save retention" in Settings modal shows a success toast only when the API save succeeds (e.g. "Retention saved"); on failure no success toast and existing error message is shown.
  - Toast uses existing toast system (kind done/label "Settings"), appears via pushToast, auto-dismisses per current settings, and does not break mobile layout (no horizontal scroll).
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000128

## Spec: Add favicon, manifest, and dynamic project tab title (T-000125)
- Type: FEAT
- Intent: Add fabicon and also manifest file. Then on the tab title, it should be the current selected project.
- Capabilities (what the project now has):
  - Favicon is present and referenced by the app shell (`index.html`, `monitor-tailadmin/index.html`) so the browser tab shows the icon.
  - Web app manifest is present and referenced (`manifest.webmanifest` + icons) with valid PWA metadata; source public assets include the manifest/icons needed for builds.
  - When a project board is opened/selected, the browser tab title shows the current selected project name (e.g. `<project> — Kanban Monitor`), not only the static default.
  - When on the projects list (no project selected), the tab title resets to the default app name (`Kanban Monitor` / `Projects — Kanban Monitor`).
  - Source (`monitor-tailadmin/`) and deployed root shell/assets stay in sync; Docker rebuild passes and served HTML/asset reflects the change.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000125

## Spec: Add toast for new agent question (click opens ticket) (T-000122)
- Type: FEAT
- Intent: add toaster for for new question from agent
- Capabilities (what the project now has):
  - When a new unanswered agent question appears for a task (detected on board poll), a toast notification is shown (not on initial page load for existing questions).
  - The toast message is clickable; clicking it opens the specific ticket (task preview modal) for that task.
  - The question toast is dismissible via the existing dismiss (X) control (>=44px touch target) and auto-dismisses using the existing toast timeout behavior; dismiss click does not open the ticket.
  - Multiple new-question events across polls/tasks show toasts without breaking existing Done-transition toasts (sound/auto-dismiss/stack cap still work).
  - No horizontal scroll at 390x844 and 1200x900; toast UI remains viewport-bounded on mobile.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000122

## Spec: Add blocked-by dependency for backlog tasks (T-000126)
- Type: FEAT
- Intent: Add dependency option for creating a backlog task. For example, this task cannot be processed if the specific ticket is not yet done. Or something like blocked by this ticket, or a related to this ticket.
- Capabilities (what the project now has):
  - A backlog task can declare one or more blocker tickets via a `Blocked by` field (comma-separated ticket IDs, e.g. `T-000001`).
  - Creating a task (API `POST /api/tasks` and the Add task UI) accepts an optional blocked-by value; empty/missing means no dependency.
  - Editing a Backlog task (API `POST /api/tasks/<id>/edit`) accepts an explicit blocked-by value to set or clear it (omit = unchanged); Backlog-only rule preserved.
  - Invalid blocker references are rejected with a clear 4xx (bad ID format or unknown task ID); self-reference is rejected.
  - `scripts/sync-board.py` parses `Blocked by` and exposes it in `board.json` (e.g. `blockedBy: ["T-..."]`) so the UI and sweep can read it.
  - `scripts/kanban-sweep.py` does not emit a run action for a queued card while any blocker is not in `State: Done`; a card becomes eligible once all blockers are Done.
  - `scripts/run-kanban-sweep.py` defensively skips dispatch for a blocked card (leaves trigger queued, logs reason) to cover races.
  - The Add task modal shows an optional "Blocked by" input (stacked label, full-width, mobile-first) and the card/preview surfaces the blocker(s) and a visible blocked indicator when not eligible.
  - AGENTS.md task-card header template includes `- Blocked by:` so manual cards follow the convention.
  - Verification: cited command/output proves (a) blocked card is not dispatched by sweep, (b) unblocked (Done blocker) card is dispatched, (c) create/edit API accepts/clears/validates blockers, (d) UI shows field and renders blocker on card at 390×844 and 1200×900 with no horizontal scroll.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000126

## Spec: Fix notification toaster sound (T-000129)
- Type: BUG
- Intent: Fix: Notification toaster has no sound
- Capabilities (what the project now has):
  - A toast notification (Done transition or new-question, triggered by poll) plays an audible sound when shown after the user has interacted with the page.
  - The "Test toaster" button in Settings produces an audible sound on click (user gesture).
  - Sound playback failure (browser autoplay block before any user gesture, or missing audio support) is handled gracefully: toast still displays, no uncaught error.
  - No new dependency added; existing toast UI/behavior (dismiss, countdown, stacking, max 4, triggers) unchanged.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000129

## Spec: Done preview modal missing Sync/Archive (T-000131)
- Type: BUG
- Intent: the preview modal of "Done" tickets are having a missing buttons like "Sync" and "Archive"
- Capabilities (what the project now has):
  - For a Done ticket, the preview modal footer shows "Sync specs & archive" and "Archive" actions (same intent as board card) alongside existing Re-run; these actions are not shown for non-Done tickets.
  - Clicking "Sync specs & archive" in the preview modal opens the existing Sync specs & archive confirmation dialog for that ticket (wired to `openSync`).
  - Clicking "Archive" in the preview modal opens the existing Archive confirmation dialog for that ticket (wired to `openArchive`); no direct destructive action and no missing confirmation.
  - New buttons have accessible names/labels, visible focus styling, and match existing modal footer action styling/sizing (emerald Sync, amber Archive, consistent with Re-run/Queue/Cancel button classes).
  - No regressions to existing preview modal actions (Re-run, Queue to <agent>, Cancel, non-Done Delete, close, steer, answers).
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000131

## Spec: Fix tab order in add-task modal blocked-by field (T-000130)
- Type: BUG
- Intent: In the add task model, the tab is not working. So, from title input tab to goal input, it's working. Goal input to block input, it's working. But from block by input to acceptance criteria, it's not working because it goes to another element. It should be continuous. when pressing the tab.
- Capabilities (what the project now has):
  - In the Add task modal, pressing Tab from Title moves focus to Goal (regression guard).
  - Pressing Tab from Goal moves focus to Blocked by input (regression guard).
  - Pressing Tab from the Blocked by input moves focus directly to the Acceptance criteria textarea, not to a suggestion option or other element, even when blocked-by suggestions are visible.
  - Pressing Shift+Tab from Acceptance criteria moves focus back to the Blocked by input.
  - Blocked-by suggestion selection still works (mouse click on a suggestion, and arrow keys + Enter to pick).
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000130

## Spec: Add project edit on list page (T-000132)
- Type: FEAT
- Intent: For project list page, add edit for the project.
- Capabilities (what the project now has):
  - Project list (Projects.vue) shows an Edit action for each project (non-destructive UI control with accessible label/tooltip)
  - Clicking Edit opens an edit modal prefilled with current name and description (directory/id read-only/displayed but not editable)
  - Submitting valid changes calls backend to persist name/description; on success modal closes and list refreshes/updates
  - Validation: title/name required (or at least non-empty per current add behavior) and backend returns clear error shown in UI on failure
  - Cancel/close does not persist changes; no regressions to Add/Remove flows
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000132

## Spec: Configurable ticket ID prefix (T-000134)
- Type: FEAT
- Intent: Add settings for the prefix of the ticket instead of just T. So, but by default, it is T. ex: <PREFIX>-000000
- Capabilities (what the project now has):
  - `kanban/settings.json` supports `ticketPrefix` (string, default `"T"`). GET `/api/settings` returns it; POST `/api/settings` accepts optional `ticketPrefix` and persists it while preserving existing `syncedRetentionDays`/`deletedArchived` behavior. Invalid prefix is rejected with 400 (must be 1-16 chars, start with a letter, alphanumeric only; normalized to uppercase).
  - New ticket creation uses the configured prefix in `<PREFIX>-000000` format (6-digit zero-padded). Default remains `T-000000` when unset/legacy settings file has no `ticketPrefix`.
  - Existing `T-` tickets continue to work unchanged (no migration/rename). Task lookup, routes (`/api/tasks/<id>/*`), blocked-by normalization, and board parsing accept ticket IDs matching a generic ticket-id pattern (`[A-Za-z][A-Za-z0-9]*-\\d+`) so legacy and configured-prefix tickets resolve.
  - `scripts/sync-board.py` and `scripts/run-kanban-sweep.py` no longer assume hardcoded `T-` for ticket ID parsing/title handling; they parse generic ticket IDs (and sync-board keeps reading filename IDs as before).
  - Settings modal (`monitor-tailadmin/src/views/Board.vue`) adds a "Ticket prefix" field (default T) that loads current value from `/api/settings` and saves it via POST `/api/settings` with success/error feedback consistent with existing settings patterns (toast on success, inline error on failure). Client blocked-by manual entry accepts the configured prefix pattern (not hardcoded `T-`).
  - Verification evidence captured: with default settings create-task produces `T-XXXXXX`; after saving prefix (e.g. `BUG`) next created task uses `BUG-XXXXXX`; existing `T-` ticket can still be opened/referenced; `scrollWidth===clientWidth` at 390x844 and 1200x900 for Settings modal.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000134

## Spec: Toaster for tickets that need human (T-000135)
- Type: FEAT
- Intent: Add toaster for a ticket that needs human, especially those hit the round of twelve over twelve.
- Capabilities (what the project now has):
  - A toast appears when a ticket becomes "needs human": Auto rounds reaches 12/12 (the round-of-twelve case), or the ticket is put on Hold for the owning agent.
  - The toast shows the ticket id, title and project, is dismissible, and auto-dismisses after the configured Toaster duration.
  - Needs-human toasts are visually and textually distinct from Done and New question toasts.
  - One toast per ticket per transition: no repeat while it stays needs-human; existing Done and New question toasts still fire unchanged.
  - Mobile-first at 360-390px: no horizontal scroll, readable stacking, dismiss control >= 44px.
  - Accessible: role=status, dismiss has an accessible name, keyboard operable, no color-only meaning.
  - Ship checklist passes: frontend build, sw.js CACHE bump, docker rebuild, served bytes verified (HTTP 200 + grep of new asset/label).
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000135

## Spec: Project-list toasters for done tasks and questions (T-000133)
- Type: FEAT
- Intent: Include toaster for completed or done tasks and also toaster for agent questions on project list page, which should be not project scope but a global scope for the existing project that needs that toaster.
- Capabilities (what the project now has):
  - On the project list page (`/`), a global fixed-position toast region shows a toast when any registered project's task transitions to Done (detected during board polling), including the project name and task id/title.
  - On the project list page, a global fixed-position toast region shows a toast when any registered project's task gains a new unanswered agent question (detected during board polling), including the project name and task id/title.
  - Project-list toasts are global across all registered projects (not limited to a single selected project) and only fire on observed transitions after the first successful load/seed (no burst for already-Done or already-existing questions on initial load).
  - Clicking a project-list toast navigates to that project's board (`/<projectId>`); the toast dismiss (X) control closes the toast without navigating. Dismiss control has >=44px touch target and visible focus ring.
  - Project-list toasts auto-dismiss using the configured toaster duration (`kanban-settings.toastDismissMs`, default 20000ms), show the shrinking countdown bar (motion respects `prefers-reduced-motion`), cap stack at 4, and play the existing notify sound on emission (graceful no-op if audio blocked/missing).
  - Existing board-page Done/question toasts keep working unchanged (same triggers/behavior) after shared toast UI extraction; no duplicate toast logic remains across views.
  - No horizontal scroll at 390x844 and 1200x900 on the project list page with toasts visible; toast UI is viewport-bounded on mobile.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000133

## Spec: Add modal to show the content of sync file (T-000121)
- Type: FEAT
- Intent: add modal to show the content of sync file.
- Capabilities (what the project now has):
  - A visible icon button (house icon-button style, with tooltip + aria-label) in the board header opens a modal that shows the content of the project's sync file (`specs.md`); existing synced status on Done cards remains visible/unchanged.
  - The icon button is discoverable in the board header action group (alongside existing header controls) so its location is unambiguous; no per-card/archived trigger changes (per latest Steer + challenger).
  - The modal is large (desktop: wide, e.g. max-w-4xl; mobile: full-width with padding) and uses the existing modal shell pattern.
  - Only the modal body is scrollable; header (title + close) stays fixed while long specs content scrolls.
  - Modal shows loading, error, and empty/missing-file states; close works via X button, backdrop click, and Escape.
  - Mobile-first: at 390px no horizontal scroll (`scrollWidth === clientWidth`), touch targets >= 44px, content wraps (no forced horizontal overflow).
  - Existing sync/archive flow (`POST /api/tasks/<id>/sync`) and existing per-card synced pills remain unchanged.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000121

## Spec: Favorite model pinned to top of model list (KAN-000001)
- Type: FEAT
- Intent: When the model is on favorite, there should be a book for the favorite model on the top of the list models.
- Capabilities (what the project now has):
  - Favorited models appear above non-favorites in the model picker list.
  - Toggling favorite/unfavorite reorders the list immediately without a reload.
  - Multiple favorites group at the top in a stable order.
  - Search results still list matching favorites first.
  - The served bundle contains the ordering (rebuilt and verified), not just the source.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000001

## Spec: Projects page (KAN-000002)
- Type: FEAT
- Intent: on projects list page, add todays notifications history on the right. when clicked opened a new tab then open that specific ticket
- Capabilities (what the project now has):
  - Projects list page (`/`) shows a "Today's notifications" panel on the right at desktop width, stacked below the project list on mobile (no horizontal scroll at 390px).
  - Panel lists today's notification events only (Done / New question / Needs human), newest first, each with task id, title, project name, kind label and time; older days are pruned.
  - Events the projects page already turns into toasts are also recorded, and the history survives a page reload within the same day (localStorage), capped to a sane max size.
  - Clicking a history entry opens a NEW browser tab at `/<projectId>?task=<taskId>` (noopener) and never navigates the current tab.
  - Board page honors `?task=<id>`: once the board loads, that ticket is selected/opened in the existing preview modal; an unknown/archived id is ignored gracefully with no error.
  - Empty state shows a friendly message when there are no notifications today; panel has an accessible heading and list semantics, and entries are keyboard operable with >=44px touch targets.
  - Unit test for the notifications composable (today filtering, pruning/cap, ticket URL); existing vitest suite still passes.
  - Ship checklist: `sw.js` CACHE bumped, `npm run build` in `monitor-tailadmin`, `docker compose up --build -d`, `curl` 200 plus served bytes contain the change.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000002

## Spec: Projects list page uses full viewport width (KAN-000003)
- Type: FEAT
- Intent: make the projects list page to use full viewport width
- Capabilities (what the project now has):
  - Projects list page content container is no longer capped by `max-w-3xl` / `lg:max-w-5xl`; it spans the full viewport width at every breakpoint.
  - Desktop `lg` two-column layout (projects list + "Today's notifications" aside) still renders side by side.
  - No horizontal scroll at 390x844 and 1200x900 (`document.documentElement.scrollWidth === clientWidth`); header, cards and project text remain readable.
  - Add / Edit / Remove project modals and the toast stack behave unchanged.
  - `sw.js` CACHE bumped; container rebuilt; served content verified (HTTP 200 + grep of the change).
  - Browser verification evidence cited at 390x844 and 1200x900.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000003

## Spec: Mobile (KAN-000004)
- Type: FEAT
- Intent: For mobile view make the agents card group collapsible
- Capabilities (what the project now has):
  - On mobile (< 640px) the agents card group in the board's agents bar can be collapsed and expanded by the user.
  - Desktop (>= 640px) keeps today's always-visible grid (1 / 2 / 4 columns) unchanged.
  - When collapsed, the agents bar header (title, model chip, sweep countdown) stays visible; only the card grid hides.
  - Toggle is a real button with an accessible name, `aria-expanded`, and `aria-controls`; touch target >= 44px.
  - Sticky layout stays correct after collapse: `--sticky-top` / `--cols-top` are recomputed from the new `#agents-bar` height (existing ResizeObserver path).
  - No horizontal scrolling at 390px wide (`document.documentElement.scrollWidth === clientWidth`).
  - Verified in the browser at 390x844 and 1200x900.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000004

## Spec: Favorite option for selected model (T-000136)
- Type: FEAT
- Intent: Add favorite option for selected model. Also can be removed.
- Capabilities (what the project now has):
  - In the model picker dialog, each model row has a favorite toggle (star) control; the selected model can be favorited.
  - Toggling a favorited model removes it from favorites (toggle off) using the same control.
  - Favorite models persist per project in board settings and are restored after reload (GET /api/settings returns them; reload shows same favorites).
  - Favorited models are visually indicated in the picker and sorted before non-favorites; existing model selection (click row to select) still works unchanged.
  - UI passes mobile gate: no horizontal scroll at 390x844 and 1200x900; favorite control has >=44px touch target and accessible name.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: T-000136

## Spec: AC checkbox marked by agents (KAN-000005)
- Type: FEAT
- Intent: Make the AC a checkbox for agents and editor or reviewer will mark it
- Capabilities (what the project now has):
  - `scripts/sync-board.py` parses each AC line into `{text, done}` (`done` true for `[x]`/`[X]`) and the board JSON exposes the done flag.
  - Board card (`monitor-tailadmin/src/views/Board.vue`) and task modal (`TaskModal.vue`) render each AC as a checkbox reflecting `done` (checked + strikethrough), with an `n/m` progress count.
  - `server.py` AC edit preserves existing `[x]` marks for unchanged items instead of rewriting every line to `[ ]` (edit block ~1123 and spec export ~1479).
  - Editor and Reviewer prompts instruct marking each completed/verified AC `[x]` on the card (global agent prompts, outside this repo: recorded as required follow-up with exact paths).
  - Tests: `test_sync_board.py` covers `[x]` parsing; `test_edit_ticket.py` covers mark preservation; full Python suite passes.
  - `sw.js` CACHE bumped, `docker compose up --build -d` run, served bytes contain the new markup (curl proof), board verified at 390x844 and 1200x900.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000005

## Spec: Blocked tickets stay queued, skipped until blocker Done (KAN-000007)
- Type: FEAT
- Intent: blocked tickets will still be added to queue by will be skipped by agents, then if the blocker ticket is "Done" then process it
- Capabilities (what the project now has):
  - A card with `- Blocked by:` keeps its queued `- Trigger:` while any blocker is not `State: Done`, and the sweep emits no run action for it.
  - Once every blocker is `State: Done`, the next sweep tick dispatches the card to its triggered agent with no manual action.
  - Missing or unreadable blocker cards count as pending, so a card never runs on an unresolvable dependency (fail closed).
  - Manual Queue/Run is refused while blocked with the pending blocker ids named, and becomes available when blockers are Done.
  - Unit tests cover no blockers, blocker not Done, blocker Done, mixed, and unknown blocker.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000007

## Spec: Order notifications newest first on projects page (KAN-000006)
- Type: FEAT
- Intent: In project list page, make the order of the notification created at descending
- Capabilities (what the project now has):
  - Today's notifications panel on the Projects page lists entries newest first by their created-at (`at`) timestamp for entries recorded in append order (the observed case; restored out-of-order buckets and equal-`at` ties are accepted limitations per the Q1 answer).
  - Projects page verified at 390x844 and 1200x900 with no horizontal overflow and notifications rendered in descending time order.
- For onboarding agents:
  - Read this entry + §1-6 above before planning.
  - Follow gates in §5 for this feature; verify as in §2.
  - Source: KAN-000006

