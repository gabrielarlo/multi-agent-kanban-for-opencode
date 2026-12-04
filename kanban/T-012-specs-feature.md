- Archived: yes
- Done at: 2026-12-04T14:58:20.231747+00:00
- Steer: it should be compacted
- Timeline: [{"at": "2026-12-03T14:26:33.774202+00:00", "event": "Reached 12/12 auto rounds (needs human)"}]
- Model: opencode-go/iceman-contributor-free
- First challenged by: kanban-challenger
- First challenged at: 2026-12-03T07:53:44.900079+00:00
- Picked up by: kanban-challenger
- Picked up at: 2026-12-03T07:53:44.900079+00:00
# T-012 - Specs Feature

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain: Planner -> Challenger -> Editor -> Reviewer
- Planner runs: 3
- Challenger runs: 2
- Auto rounds: 11
- Last: reviewer
- Goal: Add Button for Done tickets to sync
- Acceptance criteria:
  - [ ] icon button
  - [ ] it should sync to project's specs.md file (create if not existing)
  - [ ] update agents guidelines to check `specs.md` first else if `openspec` folder is present for symantic knowledge
  - [ ] auto-archive ticket after sync
- Plan: (compacted per Steer; addresses reviewer send-back + visible findings: upsert no-duplicate, unknown project rejected, Archived: yes asserted, UI browser check when UI exists. Review note was truncated in card; plan covers the visible gaps plus deferred UI/smoke noted in Implementation notes.)
  - Decided (Q1-Q4): specs.md in selected monitored project dir (from projects.json), not kanban root; content = project specs/semantic onboarding context (ticket goal/AC/outcome/plan summary/archived date folded in); upsert by ticket id; confirmation modal before sync+archive.
  - Assumptions: project selector auto-selects when 1 project else dropdown; create specs.md with `# <project> specs` header if missing; archive marker `- Archived: yes`; per-project only.
  - Files: `index.html` (Done-card sync icon + confirm modal + hide archived Done by default; `board.html` does not exist), `server.py` (`POST /api/tasks/<id>/sync`), `scripts/sync-board.py` (already carries `archived` - verify), project `AGENTS.md` (specs-first rule), target `<project>/specs.md`.
  - Steps (AC-mapped):
    1. (AC2) Server: gate sync to Done cards (409 if not Done). Resolve/validate project against `projects.json` (400 unknown). Upsert `## T-XXX - <title>` section (goal/AC/plan summary/outcome/archived date) in `<project>/specs.md` (create if missing); atomic write (lock if trivial, else atomic rename already present). Set `Archived: yes` on card; resync. Return `{id,project,specs,archived}`.
    2. (AC1,AC4) UI (`index.html`): sync icon button only on Done cards, 44px target. Confirm modal names ticket + "will archive" consequence; project selector (auto-select/ dropdown). On confirm POST sync; refresh board. No bare icon action without confirm.
    3. (AC4) Hide archived Done cards by default in board view (filter on `t.archived`); keep data carried by `sync-board.py`.
    4. (AC3) Project AGENTS.md: before planning/impl, read `specs.md` first for semantic knowledge; else `openspec/`.
    5. (check evidence, reviewer findings) Smoke check (command + observed result recorded): sync a Done card -> specs.md created in project dir with one section + card has `Archived: yes`; repeat sync same card -> no duplicate section (upsert); sync with unknown project -> 400 rejected. After UI lands: browser/UI check at 390x844 and 1200x900 (Done card shows 44px sync icon, modal confirms + project selector, archived Done hidden by default, no horizontal scroll).
  - Risks: wrong target dir (validate id); clobber (atomic write); non-Done sync (gate); archived not hidden (UI filter); mobile modal overflow (viewport-bounded).
  - Out of scope: unarchive, bulk sync, specs editor UI, global AGENTS change, cross-project aggregation.
  - To-do:
    - [x] server: Done-gate + validate project + upsert specs.md + set Archived: yes (AC2,AC4)
    - [x] index.html (Board.vue): Done-only sync icon (44x44) + confirm modal + project selector (AC1,AC4)
    - [x] index.html: hide archived Done by default (load filters !t.archived; sync-board.py carries archived) (AC4)
    - [x] AGENTS.md specs-first rule (AC3)
    - [x] smoke evidence: upsert no-dup + Archived: yes + unknown project 400; UI 390x844/1200x900 check (review findings)
- Questions:
  - [Q1] Where should specs.md live? | Options: this kanban repo root (Recommended) / selected monitored project directory
  - [Q2] What should specs.md contain per ticket? | Options: full card (goal, AC, plan, implementation notes, outcome) (Recommended) / summary only (title + goal + outcome)
  - [Q3] Should sync upsert the ticket's section if it already exists, or append a new entry each run? | Options: upsert (Recommended) / append new
  - [Q4] Should there be a confirmation modal before sync + auto-archive? | Options: yes (Recommended) / no
- Challenger verdict: approve (auto-sweep): sts at 390x844 and 1200x900 (44px icon, modal confirms + project selector, archived Done hidden, no horizontal scroll) — Step 5. **Must fix:** none. **Cheaper alternative:** none (smallest change reuses existing projects.json/board sync/card fields). Questions to ask user: - none Verdict: approve
- Implementation notes: (compacted) Server: POST /api/tasks/<id>/sync gates Done-only (409 else), validates project vs projects.json (400 unknown), upserts `## T-XXX` section in `<project>/specs.md` (create+header if missing, atomic replace), sets `Archived: yes`, resyncs board, returns {id,project,specs,archived:true}. UI (monitor-tailadmin Board.vue, built to root assets): Done-only sync icon (44x44, aria-label) opens confirm modal naming ticket + "will archive" consequence + project selector (auto-select); confirm POSTs sync then refreshes; archived hidden by default (`tasks.filter(!t.archived)`). AGENTS.md already had specs.md-first rule.
  - Check (server smoke, local PORT=18080): `POST /api/tasks/T-999999/sync {"project":"nope"}` -> 400 `{"error":"unknown project: nope"}`. `POST /api/tasks/T-999999/sync {"project":"multi-agent-kanban-style-test"}` (Done card) -> 200 `{"id":"T-999999","project":"multi-agent-kanban-style-test","specs":".../specs.md","archived":true}`; specs.md section count for T-999999 = 1; card `Archived: yes`. Repeat sync -> 200, section count still 1 (upsert no-dup). Non-Done gate: `POST /api/tasks/T-999998/sync` (Backlog) -> 409 `{"error":"sync allowed only for Done tasks (state=Backlog)"}`. Temp cards cleaned, specs.md restored.
  - Check (UI, Playwright @ http://localhost:8080, rebuilt): 1200x900 scrollWidth==clientWidth true, 14 Done-card sync buttons, first btn 44x44, modal visible with project selector (1 option) text includes "will archive the ticket". 390x844 scrollWidth==clientWidth (390==390) true, btn 44x44, modal visible (358x401 in 390px viewport), project selector present. Served sw.js=kanban-v82, index asset index-Df3LphWV.js contains "Sync specs".
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
- Answers:

  - [Q1] selected monitored project directory
  - [Q2] this specs files should contain the specs of the current project where it sets, this is additional symantic knowledge for agents as an onboarding for them so no drifting
  - [Q3] upsert (Recommended)
  - [Q4] yes (Recommended)
- Updated at: 2026-12-04T15:11:06.708935+00:00
