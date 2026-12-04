- Archived: yes
- Timeline: [{"at": "2026-12-04T13:50:17.538022+00:00", "event": "Reached 12/12 auto rounds (needs human)"}]
- Model: opencode-go/iceman-contributor-free
# T-000101 - Steer input in ticket

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain:
- Planner runs: 1
- Challenger runs: 1
- Auto rounds: 3
- Last: reviewer
- Picked up at: 2026-12-03T11:16:44.058787+00:00
- First challenged at: 2026-12-03T11:58:37.658346+00:00
- Done at: 2026-12-04T15:00:31.681689+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Goal: 
- Acceptance criteria:
  - [ ] only on preview modal
  - [ ] only on under "Planned" group
  - [ ] submitting a non-empty prompt writes it to the card as a single-line `- Steer:` field and refreshes the board
  - [ ] submitting empty or whitespace-only input is rejected with a visible message and no card write
  - [ ] submitting queues the next agent (kanban-challenger) for that Planned ticket; non-Planned submissions are rejected server-side
  - [ ] at 390x844 and 1200x900 the input shows only in the preview of a Planned card, never on a board card or another column, with no horizontal scroll
- Plan: Add a state-gated steer input inside the ticket preview modal that persists one prompt to the card and queues the next agent.
  - Decided facts (non-interactive run, no user answer available; these are assumptions, not user answers):
    - A "steer prompt" is guidance for the agent that works the ticket next. For a Planned ticket that agent is kanban-challenger.
    - Submitting persists the prompt as one top-level `- Steer:` card field (latest replaces previous, no history) and sets `- Trigger: kanban-challenger`, reusing the existing submit_answers pattern (trim, 500 char cap, flatten newlines, resync board).
    - "Under Planned group" means `- State: Planned` only. The input is hidden for every other state and is never rendered on a board card.
  - Steps:
    1. `server.py`: add `POST /api/tasks/<id>/steer` beside `submit_answers`. Validate id + JSON, require non-empty `prompt` (<= 500 chars, newlines flattened), return 409 unless `task_state(path) == "Planned"`, write via `set_field_line(path, "Steer", prompt)`, then `set_trigger_line(path, NEXT_AGENT["Planned"])` (clears Hold), call `resync_board()`, return 200. Route it in `do_POST` next to `/answers`. No new dependency.
    2. `scripts/sync-board.py`: expose `steer` in board.json via the existing `field("Steer")` helper (empty string when unset). Leave questions/answers parsing untouched.
    3. `board.html`: inside `#previewDlg` near the Questions block, add a `v-if="previewTask.state === 'Planned'"` Steer section showing the current value from `previewTask.steer`, a labelled full-width text input bound to a new ref, an inline error label, and a "Send steer" button (min 44px, `w-full sm:w-auto`). Add `sendSteer(t)` next to `sendAnswers(t)`: POST to `/api/tasks/<id>/steer`, clear input on success, call `loadData()`; on rejection show the error instead. Export new refs + method from `setup()`. No input on board cards, no other column.
    4. `sw.js`: bump `CACHE` version because board.html is cached shell (AGENTS.md ship checklist step 0).
    5. Verification (Editor): focused check that a non-empty prompt writes `- Steer:` and sets the trigger on a Planned card and that a non-Planned card is rejected; then `docker compose up --build -d`, `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` = 200 plus a content check that served board.html contains the steer markup and served sw.js has the new cache; browser at 390x844 and 1200x900 confirming preview-only, Planned-only, `scrollWidth === clientWidth`, visible focus ring. Record command + observed result in Implementation notes.
  - Risks: unflattened or overlong text could corrupt card parsing (flatten + 500 cap); UI-only gating would allow other states through the API (server 409 gate); missing CACHE bump ships stale UI; overwriting the field drops earlier prompts (accepted by assumption above).
  - Out of scope: agent prompt or sweep scheduler edits, steer history, editing/clearing a steer prompt, preview changes for non-Planned states, the questions/answers loop, tests beyond the focused check.
  - To-do:
    - [ ] Add `/api/tasks/<id>/steer` handler + route in `server.py`
    - [ ] Expose `steer` in `scripts/sync-board.py`
    - [ ] Add gated steer input + `sendSteer` in `board.html`
    - [ ] Bump `CACHE` in `sw.js`
    - [ ] Run focused server check + rebuild/curl + mobile/desktop browser checks; record evidence in Implementation notes
- Challenger verdict: approve (auto-sweep): Verdict: approve
- Implementation notes: Verified existing steer implementation is present and fixed gaps.
  - server.py: enforced Planned-only gate for POST /api/tasks/<id>/steer (returns 409 for non-Planned states); keeps existing reset/append/timeline/resync behavior.
  - monitor-tailadmin/src/components/TaskModal.vue: added missing `canSteer` (Planned only) and restored steer form body (label+textarea+Send steer, min-h 44px, w-full sm:w-auto) in preview modal; confirm-delete block kept outside steer block.
  - sync-board.py already exposes `steer`/`steerHistory`; sw.js CACHE bumped to kanban-v85; rebuilt dist copied to root assets/index.html.
  - Checks (commands + observed):
    - `python3 -m unittest test_steer.py -v` -> Ran 6 tests in 2.030s, OK (6/6 pass: parse/timeline, bad-timeline tolerant, done rejected, empty rejected, non-stuck resets+requeues, stuck resets+logs).
    - Focused endpoint check (inline, same Handler): Planned POST -> 200 {"steer":"hello steer","reset":true} and card wrote `- Steer: hello steer`, `- Trigger: kanban-challenger`, `- Auto rounds: 0`; empty -> 400 "prompt is required"; Backlog/Challenged/Review/In Progress/Done -> 409.
    - `PATH="/usr/local/bin:/opt/homebrew/bin:$PATH" docker compose up --build -d` -> Container kanban-monitor Started.
    - `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` -> 200; `curl -s http://localhost:8080/sw.js | grep CACHE` -> `const CACHE = "kanban-v85";`; served bundle contains `Steer input` (`curl -s http://localhost:8080/index.html` asset grep -> Steer input).
    - Live server probes: POST /api/tasks/T-000101/steer {"prompt":"   "} -> 400 {"error":"prompt is required"}; POST /api/tasks/T-999999/steer {"prompt":"hi"} -> 404; POST /api/tasks/T-000101/steer {"prompt":"test"} (In Progress) -> 409 {"error":"steer not allowed for state: In Progress"}.
    - Playwright UI (390x844, Planned T-010 preview): steerVisible=true textareaVisible=true sendVisible=true scrollWidth=390 clientWidth=390 noHScroll=true. In Progress T-000101 preview: steerVisible=false textareaCount=0. 1200x900 Planned preview: steerVisible=true textareaVisible=true sendVisible=true scrollWidth=1200 clientWidth=1200 noHScroll=true. Textarea focus computed style: outline 2px solid (visible focus ring).
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T15:11:11.256130+00:00
- Steer: this is only implemented. just make sure it is present
