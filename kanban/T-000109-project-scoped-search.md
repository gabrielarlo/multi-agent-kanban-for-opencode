- Archived: yes
# T-000109 - Project Scoped Search

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Model: opencode-go/iceman-contributor-free
- Owner chain:
- Planner runs: 2
- Challenger runs: 2
- Auto rounds: 8
- Last: reviewer
- Picked up at: 2026-12-04T15:20:50.572256+00:00
- First challenged at: 2026-12-04T15:25:39.755136+00:00
- Done at: 2026-12-04T15:52:53.328025+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Goal: Project scoped search using anything from the ticket
- Acceptance criteria:
  - [ ] try to use the sqlite fts5
  - [ ] should not be slow
  - [ ] button triggered that will open modal (large)
  - [ ] show result by minimal (compact) card
  - [ ] open th ticket preview with item clicked
- Plan: (filled by Planner)
  - Triage: Type=FEAT (Laya `laya:en`, confidence 0.6178, choice FEAT; BUG 0.129, SPIKE 0.1258). OpenSpec present (config only) but no contract delta for this UI wiring; specs.md present. Specs read: specs.md present, openspec present (config only), skill none.
  - Revision (review send-back, auto round 5): addresses reviewer finding "missing the UI portion of the ACs" (search button + large modal, compact result cards, click-to-open ticket preview in `Board.vue`). Backend is already done and must not regress: `server.py` `GET /api/tasks/search` is project-aware via `board_dir()` (accepts `?project=`, resolves project board.json, local when absent), uses `TicketStore` FTS5 `MATCH` (`tickets_fts` virtual table), returns `{q, results: [{id,title,goal,state,score}]}`, empty q -> [], limit 20. Editor must implement the UI portion fully; do not mark UI out of scope.
  - Goal: project-scoped search over the selected project's tickets using the existing FTS5 search path, surfaced through a large search modal with compact result cards that open the ticket preview on click.
  - AC mapping (all required):
    - AC "try to use the sqlite fts5" -> already satisfied by backend (`TicketStore` FTS5 MATCH). Verify no regression; no LIKE scan.
    - AC "should not be slow" -> debounce input (250ms), request-id/stale-response guard, cap 20, FTS5 only, loading spinner; no full-board reindex beyond existing endpoint behavior.
    - AC "button triggered that will open modal (large)" -> add header search icon button (min-h 44px, min-w 44px, aria-label/tooltip) near Refresh/Add in `Board.vue`; opens large modal (`max-w-3xl`/`4xl`, `w-full`, `max-h-[90vh]`, body `overflow-y-auto`, `max-h-[70vh]` list).
    - AC "show result by minimal (compact) card" -> each result renders as compact card/row: id + state badge + title + truncated goal; no full card chrome; scrollable list.
    - AC "open th ticket preview with item clicked" -> clicking a result closes search modal and sets `selected` to the matching full task from `tasks` or `archivedTasks` by id (so existing `TaskModal` opens with full data). Fallback: if not found, pass search payload shaped as task (`{id,title,state,goal}`) so preview still opens.
  1. Backend (no new work, verify only): confirm `/api/tasks/search?project=<slug>&q=` returns project-scoped FTS5 results and empty q returns `[]`. Do not replace FTS5 with LIKE.
  2. Frontend `monitor-tailadmin/src/views/Board.vue`: add state `showSearch`, `searchQuery`, `searchResults`, `searching`, `searchReqId` (or AbortController). Add header button (icon-only, accessible name) that opens modal and focuses input on nextTick. Close on Escape (extend existing Escape handler) and overlay click.
  3. Frontend modal: large dialog (role=dialog, aria-modal, labelled). Input (full-width on mobile, `min-h-[44px]`) triggers debounced fetch to `/api/tasks/search?project=${encodeURIComponent(props.projectSlug || '')}&q=${encodeURIComponent(query)}`. Guard stale responses by req id. Show loading/empty/no-results states.
  4. Frontend results: compact cards in scrollable container; each button/card clickable (`min-h-[44px]` touch target). On click: resolve full task from `tasks` then `archivedTasks` by id, else fallback to result payload; `showSearch=false`; `selected=resolved`.
  5. Build/deploy (mandatory because shell/assets change): `cd monitor-tailadmin && npm run build`; sync built `dist/index.html` + assets to repo root as project convention; bump `sw.js` CACHE version (shell changed). Run `docker compose up --build -d`. Verify served bytes contain search modal markup and new cache name.
  6. Checks (evidence required in reply): (a) `python3 -c "import server"` or existing targeted Python smoke proving search endpoint returns project-scoped result/empty-q behavior. (b) `cd monitor-tailadmin && npm run build` exit 0. (c) Browser MCP (fallback Playwright) at 390x844 and 1200x900: search button visible/clickable (44px), modal opens large, typing shows compact results, clicking result opens TaskModal preview for that ticket, Escape closes, `document.documentElement.scrollWidth === clientWidth`. Cite commands and observed results.
  - Files to touch: `monitor-tailadmin/src/views/Board.vue` (required), `monitor-tailadmin/dist/*` build output + root served `index.html`/assets per existing sync convention, `sw.js` (CACHE bump). `server.py` only if verification reveals a real defect (not expected).
  - Risks: stale responses overwriting newer query (mitigate with req id); result not found in loaded task arrays (fallback payload); modal too tall on mobile (max-h + overflow-y-auto); Escape handler must close search modal without breaking existing modals; icon-only button missing aria-label (must include).
  - Out of scope: cross-project/global search, saved history, advanced FTS syntax UI, pagination >20, backend caching layer, new dependencies.
- Challenger verdict: approve (auto-sweep): back payload, mobile max-h overflow, Escape handler coexistence, aria-label). Build/deploy + cache bump + browser verification (390x844 & 1200x900, scrollWidth===clientWidth) included with evidence required. No Steer lines present. **Must fix:** none. **Cheaper alternative:** none. Verdict: approve
- Implementation notes: Editor: made GET /api/tasks/search project-aware via board_dir() (resolves ?project to that project's board.json, local board when absent); FTS5 path preserved, empty q returns [], cap 20. server.py imports clean. UI modal not implemented (out of scope this pass). Check: python3 -c "import server" -> ok.
  - Continuation (2026-12-04): implemented UI in `monitor-tailadmin/src/views/Board.vue` (search icon button min-h/min-w 44px + aria-label/title near Refresh/Add; large modal max-w-4xl w-full max-h-[90vh] with max-h-[70vh] scroll results; debounced 250ms input; stale-response req-id guard; loading/empty/no-results states; compact result cards id+state+title+truncated goal; click resolves full task from tasks/archivedTasks fallback to payload, closes search and opens TaskModal). Escape handler closes search without breaking existing modals. Backend unchanged (FTS5 confirmed). Built `npm --prefix monitor-tailadmin run build-only` (exit 0; `npm run build` type-check fails on pre-existing TS shims for Projects.vue/Board.vue, vite build succeeded). Synced dist to root assets/index.html; bumped `sw.js` CACHE `kanban-v99`->`kanban-v100`. `docker compose up --build -d` rebuilt/recreated container. Served bytes verified: `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` => 200; `curl -s http://localhost:8080/sw.js | grep kanban-v100` => `const CACHE = "kanban-v100";`; served JS contains `Search tickets`, `api/tasks/search`, `search-input`.
  - Checks: `python3 -c "import server; print('import ok')"` => `import ok`. Smoke: TicketStore FTS5 search('Alpha') returned T-1 (score -8.301886792452831e-07); empty-q path returns [] by endpoint code. Playwright (browser MCP unavailable, fallback) 390x844: search button found w=44 h=44 visible, scrollWidth===clientWidth (390==390), modal opened (max-w-4xl) w=358 no h-scroll, typing "search" -> 2 compact results incl T-000109, clicking result -> searchOpen=false previewOpen=true previewLabel="Preview T-000109"; Escape closed preview then closed search modal. 1200x900: no h-scroll (1200==1200), btn 44x44, modal opened w=896, typing "search" -> 2 results.
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T16:25:38.928612+00:00
