- Archived: yes
# T-000117 - Auto fill title

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Model: opencode-go/iceman-contributor-free
- Owner chain:
- Planner runs: 1
- Challenger runs: 1
- Auto rounds: 4
- Last: reviewer
- Picked up at: 2026-12-04T17:02:23.543849+00:00
- First challenged at: 2026-12-04T17:06:26.799670+00:00
- Done at: 2026-12-04T17:16:22.636600+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Updated at: 2026-12-04T17:19:12.360414+00:00
- Goal: when creating new backlog,  allow to add using "Goal" input only, then when Title is empty, auto generate it upon planner agent
- Acceptance criteria:
  - [ ] Create-task UI allows submitting a new Backlog item when Goal is non-empty and Title is empty (Title no longer required in that case).
  - [ ] Server `POST /api/tasks` accepts Goal-only creation (title empty, goal non-empty), creates a Backlog card with a placeholder title, and returns 400 only when both title and goal are empty.
  - [ ] Goal-only creation produces a stable card/slug (slug derived from goal when title missing) and the card remains parseable by `sync-board.py` (no broken heading).
  - [ ] When a planner picks up a card whose title is empty/placeholder ("Untitled" or blank heading title), the planner generates a concise title from the Goal, updates the card heading/filename-safe title usage as needed, and records the generated title in the plan/notes; non-placeholder titles are not overwritten.
  - [ ] Existing title-required edit flow remains unchanged (edit still rejects empty title).
- Plan:
  - Triage: Type=FEAT. Evidence: Laya `laya:en` task_kind FEAT confidence 0.4729 (<0.60, fallback). Jev `jev_classify` FEAT confidence 0.98 (higher) -> FEAT accepted.
  - Specs read: specs.md present, openspec present (config only, no contract delta needed for this small UI/API/agent-rule change), skill none.
  - Files to touch: `server.py` (`create_task` validation + placeholder/slug when title empty); `monitor-tailadmin/src/views/Board.vue` (add modal label/placeholder copy, disabled condition, `createTask` payload allows goal-only); `~/.config/opencode/agents/kanban-planner.md` (planner rule: auto-generate title when missing/placeholder); `test_edit_ticket.py` or new focused server test (goal-only create case, empty-title+empty-goal rejected). Optional tiny guard in `scripts/sync-board.py` only if empty title renders badly (prefer no change if parse already safe).
  - Steps (AC-mapped):
    1. (AC2,AC3) `server.py` `create_task`: change validation to reject only when both `title` and `goal` are empty (`error: "title or goal is required"`). If title empty, set `title = "Untitled"` placeholder for the card heading/response, but derive slug from goal (`slug` source = goal when title missing) so filename is meaningful. Keep AC default behavior unchanged.
    2. (AC1) `Board.vue` add modal: make Title optional in UI (label/placeholder hint e.g. "Title (optional)" / keep Goal). Enable Create when `newTitle.trim() || newGoal.trim()`; keep disabled while creating. Send trimmed title/goal as today.
    3. (AC4) `kanban-planner.md` (global agent def): add explicit rule - if card title is empty or placeholder `Untitled` (or heading title missing), generate a short concrete title from Goal (<= 60 chars, no quotes), update the card heading `# <id> - <title>` in place before/with planning, and note "Title auto-filled from Goal" in plan notes. Do not overwrite a real non-placeholder title.
    4. (AC5) Confirm `edit_task` keeps `title is required` (no change). Add/adjust a small deterministic test covering goal-only create success + both-empty rejection + edit still requires title.
    5. Verify: run focused Python test(s); manual/API smoke for POST /api/tasks with goal-only payload; confirm board sync shows placeholder then planner can fill.
  - Risks: placeholder title may surface briefly in UI until planner runs (acceptable per goal); renaming heading only does not rename file slug (acceptable, id is canonical) - do not rename files automatically. Global agent file is outside repo (requires editing `~/.config/opencode/agents/kanban-planner.md`).
  - Out of scope: auto-generating title on server via LLM, renaming existing task filenames, changing edit/create for non-Backlog states, bulk-retitling old cards.
- Challenger verdict: approve (auto-sweep): o slug is computed from goal before applying the `Untitled` display placeholder (plan already states slug source = goal when title missing). **Cheaper alternative:** none (smallest coherent touch set: server + Board.vue + planner rule + focused test). Questions to ask user: - none Verdict: approve
- Implementation notes:
  - `server.py` `create_task`: rejects only when both title and goal are empty (`title or goal is required`); slug derived from goal when title missing; placeholder title set to `Untitled` after slug so goal-only cards get a stable meaningful filename and a parseable heading.
  - `monitor-tailadmin/src/views/Board.vue`: Add modal Title label/placeholder marked optional; Create enabled when title or goal is non-empty (still disabled while creating).
  - `~/.config/opencode/agents/kanban-planner.md` (global, outside repo): added "Title auto-fill (goal-only cards)" rule to generate <=60-char title from Goal when heading is Untitled/missing, update heading in place, note `Title auto-filled from Goal`.
  - `test_edit_ticket.py`: added goal-only create success + both-empty rejection tests; existing edit-still-requires-title test unchanged/passing.
  - AC mapping: AC1 UI allow goal-only submit; AC2 server accepts goal-only / rejects both-empty; AC3 slug from goal + Untitled heading parseable; AC4 planner rule added; AC5 edit title-required unchanged.
  - Check: `cd /Volumes/PANDORA/PROJECTS/multi-agent-kanban-style-test && /opt/homebrew/bin/python3 -m unittest test_edit_ticket.py -v` -> Ran 7 tests in 3.550s, OK (includes goal-only create success, both-empty 400, edit missing-title 400).
  - Smoke: python heading parse sanity for `# T-000123 - Untitled` -> `T-000123 | Untitled`.
  - No Steer lines on card.
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-05 auto-approved by kanban-reviewer
