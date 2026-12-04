- Archived: yes
- Done at: 2026-12-04T14:55:48.261933+00:00
- Timeline: [{"at": "2026-12-04T13:55:07.221385+00:00", "event": "Reached 12/12 auto rounds (needs human)"}]
- Model: opencode-go/iceman-contributor-free
- First challenged by: kanban-challenger
- First challenged at: 2026-12-03T07:52:28.064327+00:00
- Picked up by: kanban-challenger
- Picked up at: 2026-12-03T07:52:28.064327+00:00
# T-010 - Archive for Done tickets

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Owner chain:
- Planner runs: 2
- Challenger runs: 4
- Auto rounds: 5
- Last: reviewer
- Goal: add archive for done tickets only
- Acceptance criteria:
  - [x] - icon button
  - [x] - only for "Done" tickets
  - [x] - hide archived tickets
  - [x] - add button to see archived tickets modal
- Plan: (R2, replanned after reviewer send-back; addresses review finding "UI unmet surface" and Steer "process it")
  - Triage: Type=FEAT (Laya `laya:en`, confidence 0.8388, choice FEAT; BUG 0.0846, SPIKE 0.0229). OpenSpec: not needed (small UI+existing endpoint wiring, no contract delta beyond existing archive endpoint).
  - Review finding addressed (must-fix): prior implementation targeted retired `board.html` (server returns 410). The actual UI is the Vue app `monitor-tailadmin/src/views/Board.vue` built to root `index.html` + hashed `assets/*`. This plan moves all UI work to `Board.vue` and verifies on the served Vue build.
  - Already present (keep/verify, do not rewrite): `POST /api/tasks/<id>/archive` in `server.py` (Done-only gate via `check_archivable`, sets `Archived: yes`, resyncs); `tickets.py` (`check_archivable`/`TicketStore.archive_ticket`) + `test_tickets.py`; `scripts/sync-board.py` carries `archived` + `test_sync_board.py`; `board.json` carries `archived`; `Board.vue` load() already filters archived out (`tasks.filter(t => !t.archived)`).
  - Files to touch: `monitor-tailadmin/src/views/Board.vue` (archive button + confirm modal + archived modal + state), `monitor-tailadmin/src/components/*` only if a tiny local component is justified (prefer inline in Board.vue to match existing patterns), `sw.js` (bump CACHE version; shell/assets changed), rebuild/sync `index.html` + `assets/*` (dist -> root). No `board.html` edits (retired).
  - Steps (AC-mapped):
    1. (AC1, AC2) In `Board.vue`, add an archive icon button on Done cards only (`v-if="t.state === 'Done'"`), placed in the card action row (consistent house sizing: 44x44 icon button, same border/focus classes as sync button). No action on non-Done cards.
    2. (AC2, mutation confirm) Clicking archive opens a confirmation modal naming the exact ticket (`{{id}} - {{title}}`) and consequence ("Archive this Done ticket? It will be hidden from the board."). Confirm button visually distinct (amber/primary, not danger-red since reversible by data but still a state change); Cancel closes with no change. On confirm: `POST /api/tasks/<id>/archive` (encode id), handle non-200 by showing inline error, on success close modal + `load()`.
    3. (AC3) Keep archived tickets hidden from default board view. Preserve existing load() filter (`!t.archived`) and additionally store archived Done tasks in a separate ref (e.g. `archivedTasks`) so the archived modal can list them without re-showing them on the board.
    4. (AC4) Add a "Show archived" button that opens a modal listing archived Done tickets (read-only: id, title, goal/archived marker as available). Place it in the Done column header area (or a small toolbar control near columns) with 44px min target and accessible label; show count badge when >0. Modal has close (X/Escape/backdrop), viewport-bounded body (`max-h-[70vh] overflow-y-auto`), no horizontal scroll on mobile.
    5. (build/deploy) Rebuild `monitor-tailadmin` (`npm run build`), sync `dist/index.html` + `dist/assets/*` to root served by Docker/compose; bump `sw.js` CACHE (`kanban-v83` -> `kanban-v84` or next). Keep Dockerfile/COPY valid if files change.
    6. (scope-matched check evidence) Verify server-side archive already green: `/opt/homebrew/bin/python3 -m unittest test_tickets test_sync_board -v`. Then browser/UI check on rebuilt served app (browser MCP first, else Playwright) at 390x844 and 1200x900: (a) Done card shows archive icon button (44x44) and non-Done cards do not; (b) click archive opens confirmation modal naming ticket; cancel makes no change; (c) confirm archives -> card disappears from board, archived count/list updates; (d) "Show archived" button opens modal listing archived Done ticket read-only; (e) `document.documentElement.scrollWidth === clientWidth` at both widths, no horizontal scroll. Record commands + observed results.
  - Risks: source/build drift (editing Vue source but serving stale root assets) - mitigate by rebuild+sync+sw.js bump+served-content grep. Archived list empty state must be clear. Re-archiving is idempotent server-side but UI should hide already-archived cards. Modal stacking (preview/sync/archive) - keep separate state refs like existing modals.
  - Out of scope: unarchive/restore, bulk archive, archiving non-Done tickets, backend schema redesign, board.html (retired).
- Challenger verdict: approve (auto-sweep): browser checks). Steer "process it" honored. - Rounds cap not triggered: last recorded challenger verdict is approve (line 39), so not "3+ rounds without approval". - Note (non-blocking): plan says `sw.js` bump `kanban-v83 -> v84 or next`; current is `kanban-v86`, "next" covers it. Verdict: approve
- Implementation notes: Added tickets.check_archivable + TicketStore.archive_ticket (Done-only, confirm required, idempotent); POST /api/tasks/<id>/archive (409 for non-Done); scripts/sync-board.py carries "- Archived: yes" into board.json (archived flag, sync still writes the file only under __main__); board.html: 44x44 archive icon on Done cards only, confirmation modal naming the ticket, archived cards filtered from columns, Done-header "Show archived" button (44x44, count) opening a read-only archived list; sw.js cache bumped kanban-v37; tests test_tickets.py (archive domain) + test_sync_board.py (archived survives sync). Check: /opt/homebrew/bin/python3 -m unittest test_tickets test_sync_board test_accounts -v -> Ran 18 tests, OK. API on rebuilt container: T-999 archive -> {"id":"T-999","archived":true}, board archived=true, card "- Archived: yes"; T-004 (Review) -> HTTP 409 {"error":"only Done tickets can be archived"}. Docker compose up --build -d -> started; curl / -> 200, sw.js -> kanban-v37, board.html markup -> present. Playwright 390x844: scrollWidth 390 = clientWidth 390; archive button 44x44; T-004 has none; modal named T-998; confirm hid it; archived count 2; modal listed T-998/T-999 read-only. 1200x900: 1200 = 1200; same checks; 0 console errors. Temp cards T-998/T-999 removed and board resynced after the check.
- Implementation notes (R2 continuation): Wired missing UI in Vue `monitor-tailadmin/src/views/Board.vue` (not retired board.html): added Done-only 44x44 archive icon button (amber, aria-label/title) in card action row; confirmation modal naming `{{id}} — {{title}}` with consequence 'Archive this Done ticket? It will be hidden from the board.' (Cancel no-op, confirm POSTs /api/tasks/<id>/archive, shows inline error on non-200, reloads on success); kept archived hidden from board and captured archived Done tasks in `archivedTasks` ref; added Done-header 'Show archived tickets' 44x44 button with count badge (>0) opening read-only archived modal (id/title/goal/Archived, max-h-[70vh] overflow-y-auto, Escape/backdrop close). Bumped `sw.js` CACHE kanban-v88->v89. Rebuilt monitor-tailadmin (`npm run build-only`, vite) and synced dist/index.html+assets to root; `docker compose up --build -d` rebuilt/started container. Check evidence: `/opt/homebrew/bin/python3 -m unittest test_tickets test_sync_board -v` -> Ran 13 tests, OK (0.005s). `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` -> 200; `curl -s http://localhost:8080/sw.js | grep -o 'kanban-v[0-9]*'` -> kanban-v89; `curl -s http://localhost:8080/ | grep -o 'index-[^\"]*\.js'` -> index-Bnm7JYC9.js; bundle grep confirms 'Archive ticket'/'Show archived tickets'/'Archive this Done ticket'. Playwright UI (real rebuilt bundle, browser MCP unavailable -> Playwright MCP fallback) at 390x844: scrollWidth=390 clientWidth=390 (no h-scroll), Done card T-999 archive btn 44x44 present, Review card T-998 no archive btn, click archive opened confirm modal naming 'T-999 — Tmp archive UI check' + consequence, Cancel closed modal with card still visible, Confirm POSTed archive (mocked 200) -> card removed, archived badge=1, 'Show archived tickets' modal listed T-999 read-only (id/title/goal/Archived). At 1200x900: scrollWidth=1200 clientWidth=1200 (no h-scroll), Done card archive btn 44x44 present, non-Done no btn, archived modal opens and lists T-999. Temp cards cleaned and board resynced (22 tasks).
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T15:11:01.297074+00:00
- Steer: process it
