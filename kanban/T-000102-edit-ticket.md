- Archived: yes
- Timeline: [{"at": "2026-12-04T05:00:35.612462+00:00", "event": "Reached 12/12 auto rounds (needs human)"}]
- Model: opencode-go/iceman-contributor-free
# T-000102 - Edit Ticket

- State: Done
- Type: FEAT
- Trigger:
- Hold:
- Owner chain:
- Planner runs: 2
- Challenger runs: 3
- Auto rounds: 7
- Last: reviewer
- Picked up at: 2026-12-03T11:45:34.605633+00:00
- First challenged at: 2026-12-04T05:12:25.196864+00:00
- Done at: 2026-12-04T05:53:32.033048+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Goal: Allow editing a ticket's core fields while it is in Backlog.
- Acceptance criteria:
  - [ ] A Backlog ticket exposes an Edit action in the board UI that opens a prefilled edit form.
  - [ ] Edit allows changing title, goal, and acceptance criteria (same core fields as Add task); saving persists changes to the task card and refreshes the board.
  - [ ] When a ticket is not in Backlog, edit is hidden in the UI and the server rejects edit requests with 409.
  - [ ] Validation matches create: title required; empty AC falls back to `TBD`-equivalent handling consistent with create.
  - [ ] Scope-matched check evidence is recorded (Backlog edit works, non-Backlog edit rejected/hidden).
- Questions:
  - [Q1] What does "Edit Ticket" allow editing (title, goal, acceptance criteria, other fields), and where should the edit UI appear? | Type: text
  - [Q2] When a ticket is not in Backlog, should edit be hidden, disabled, or rejected with an error? | Type: radio | Options: hidden / disabled / rejected with error
  - [Q3] Confirm timeout assumptions A1-A5 as the intended scope for T-000102? | Type: radio | Options: Confirm assumptions / Change scope
  - [Q4] For AC4, should empty acceptance criteria on edit normalize to `TBD` exactly like create? | Type: radio | Options: Yes, same as create / No, different behavior
- Answers:
  - [Q2] Timeout assumption (30s, proceeded on best judgment): hidden in UI; server rejects non-Backlog edit attempts with 409.
  - [Q3] Timeout assumption (30s, proceeded on best judgment): Confirm assumptions. A1-A5 accepted as intended scope for T-000102.
  - [Q4] Timeout assumption (30s, proceeded on best judgment): Yes, same as create. Empty acceptance criteria on edit normalizes to `TBD` (same behavior/handling as create).
- Assumptions (decided facts, timeout proceed):
  - A1: Editable fields are title, goal, acceptance criteria only. Type/State/Trigger/agent counters remain system-managed.
  - A2: Edit UI is a modal dialog prefilled from the task, opened by an Edit action on Backlog cards; pattern follows existing Add task modal in `board.html`.
  - A3: Non-Backlog tickets: edit control hidden in UI; API returns 409 if edit attempted.
  - A4: Edit endpoint shape: `POST /api/tasks/<id>/edit` (or `PUT`) accepting `{title, goal, ac}`; server validates Backlog state before writing. Exact method chosen during implementation to match existing server style (`POST` preferred for consistency).
  - A5: Editing rewrites only the editable card fields and preserves runner-owned metadata/counters/history.
  - A6 (Q3, decided): A1-A5 confirmed as intended scope for T-000102; no scope change.
  - A7 (Q4, decided): Empty acceptance criteria on edit normalizes to `TBD`, exactly matching create behavior (AC4 confirmed).
- Plan:
  - Triage: Type=FEAT (Laya `laya:en`, confidence 0.78, choice FEAT; BUG 0.10, SPIKE 0.05).
  - Challenger verdict incorporation (2026-12-04 timeout proceed): addressed both must-fix items from block verdict - Q3 confirmed A1-A5 scope (A6), Q4 confirmed empty AC normalizes to `TBD` same as create (A7). No open questions re-asked.
  1. **Server API (`server.py`)**: add edit handler/route (e.g. `POST /api/tasks/(T-\d+)/edit`). Read JSON body, validate `title` required (400 on missing/empty). Normalize `goal`/`ac` exactly like `create_task`: empty AC falls back to `TBD`-equivalent handling consistent with create (A7/AC4). Load task path; reject 404 if missing, 409 if `task_state(path) != "Backlog"` (A3). Update only title, goal, acceptance criteria lines in the task markdown; preserve all other fields/counters/history (A5). Update `Updated at`. Resync board. Return 200 with `{id,title}`.
  2. **Board UI (`board.html`)**: add Edit button on Backlog cards (card action row, near Preview/Delete), visible only when `t.state === 'Backlog'` and not working. Add edit dialog/form state (prefilled `title/goal/ac`), `openEdit(t)`, `closeEdit()`, `onEditSubmit()` calling the new endpoint. Reuse modal pattern/styling from Add task; edit is a state-changing mutation - include a lightweight save confirmation naming target/consequence per global rule before submitting.
  3. **Board data/sync**: ensure `sync-board.py`/board payload already carries `title, goal, ac` (it does); no schema change expected. Verify resync reflects edits.
  4. **Tests/checks**: add/extend Python tests near existing server/task tests (`test_steer.py` style or new focused test) covering: Backlog edit success persists fields; empty AC on edit normalizes same as create (`TBD` behavior, A7); non-Backlog edit returns 409 and UI hides Edit action; missing title returns 400. Record command + observed output as scope-matched evidence.
  5. **Risks**: naive line replacement could corrupt runner-owned fields - update by parsing known field markers, not whole-file template overwrite. Concurrent sweep edits: keep write small and preserve unrelated lines. AC formatting must match existing card format.
  6. **Out of scope**: editing non-Backlog tickets, editing Type/State/owner/counters, rich markdown editor, bulk edit, audit history beyond Updated at.
- Challenger verdict: approve (auto-sweep): - **Verdict:** approve - **Must fix:** none - **Cheaper alternative:** none - **Questions to ask user:** none Verdict: approve
- Implementation notes:
  - Server: added `POST /api/tasks/<id>/edit` in `server.py`; validates title required (400), rejects non-Backlog with 409, 404 when missing. Normalizes empty AC to `TBD` same as create. Updates only title/Goal/AC block and Updated at; preserves runner-owned fields/history. Reuses `resync_board()`.
  - UI: added Edit action on Backlog cards (hidden when not Backlog or working) in `board.html`; opens prefilled modal (title/goal/AC). Save requires lightweight inline confirmation naming target/consequence before POSTing to `/api/tasks/<id>/edit`; refreshes board on success.
  - Check evidence:
    - `python3 test_edit_ticket.py -v` (temp TASKS_DIR, FakeHandler/ThreadingHTTPServer) -> 5 tests, OK (2.533s). Covers Backlog edit persists fields+preserves metadata, empty AC -> `TBD`, non-Backlog 409, missing title 400, missing task 404.
    - Live smoke against rebuilt container `http://localhost:8080` (sw.js `kanban-v50`, board has `openEdit`): create T-000112 Backlog -> POST /edit title/goal/ac persisted in board.json; empty AC normalized to `["TBD"]`; empty title -> 400; POST /edit on non-Backlog T-001 -> 409 "edit allowed only in Backlog"; DELETE cleanup 200.
    - Playwright browser verification (`browser_navigate` + `browser_find` + `browser_click` + `browser_snapshot`): Edit ticket button present on 3 Backlog cards (T-011/T-000109/T-000111), absent on non-Backlog action rows; clicking T-011 Edit opened modal "Edit backlog item / Editing T-011 in Backlog" prefilled with Title="Dark Mode", Goal="Add Dark mode toglle", AC="icon button\npersist on cookies\nuse the system defaults by default", with Cancel/Save changes.
- Review findings: approve (auto-sweep): ible on Backlog, absent on non-Backlog, modal prefilled). Code inspection aligns with recorded evidence. ## Missing tests - No risky gaps identified. UI visibility is covered by recorded Playwright smoke; server behavior covered by 5 unit/integration tests. ## Delegated to - none Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T14:17:41.821857+00:00
- Steer: proceed
