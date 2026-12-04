- Archived: yes
# T-000111 - Modal only Steer Prompt

- State: Done
- Type: FEAT
- Trigger:
- Hold: 
- Model: opencode-go/beam-contributor
- Owner chain:
- Planner runs: 1
- Challenger runs: 1
- Auto rounds: 4
- Last: reviewer
- Picked up at: 2026-12-04T15:16:20.693514+00:00
- First challenged at: 2026-12-04T15:20:50.572287+00:00
- Done at: 2026-12-04T15:28:08.910887+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Updated at: 2026-12-04T16:34:43.976199+00:00
- Goal: Show the steer prompt on modal view only
- Acceptance criteria:
  - [ ] persist the prompt for additional context for agent
  - [ ] don't show the prompt on tasks list
- Plan:
  Triage: Type=FEAT (Laya `laya:en`, confidence 0.7294, choice FEAT; BUG 0.1149, SPIKE 0.0655). OpenSpec: not needed (UI scoping + existing steer endpoint already present; no contract delta).
  Goal: keep the steer prompt (input + history) in the preview modal only; persist it as additional agent context; never render it on board cards (tasks list).

  Current state (observed):
  - Steer input + history already live in `monitor-tailadmin/src/components/TaskModal.vue` (modal only), gated by `canSteer` (Planned state).
  - Persistence already in `server.py` `steer_task`: appends `- Steer:` to the card (history), resets rounds, re-queues next agent; `scripts/sync-board.py` exposes `steer`/`steerHistory`.
  - Agent context already wired: `scripts/run-kanban-sweep.py` STEER constant instructs agents to read `- Steer:` lines; agent prompt says "Read kanban/<file>".
  - Board cards in `monitor-tailadmin/src/views/Board.vue` do not render steer (verified by grep). No steer leakage on tasks list.

  Steps (AC-mapped):
  1. (AC2) Audit board cards: grep `monitor-tailadmin/src/views/Board.vue` and built bundle for steer/Steer on card render; remove any steer badge/text if present (expected: none). Confirm no steer UI on Backlog/Planned/... cards.
  2. (AC1) Verify persistence + agent context: confirm `steer_task` writes `- Steer:` (already); confirm sweep agent prompt includes steer context. Optional small enhancement: inject the latest steer text explicitly into the agent prompt in `run-kanban-sweep.py` (in addition to the existing STEER constant) so agents receive it as additional context without relying solely on card read. If added, keep prompt concise (<=200 chars of steer).
  3. (AC2) Modal-only verification: steer input/history only in TaskModal.vue; gated to Planned; full-width textarea, min-h 44px button, body-only scroll (max-h 70vh), no horizontal scroll.
  4. Verification (Editor): 
     - `python3 -m unittest test_steer.py -v` (expect OK).
     - Rebuild `monitor-tailadmin` (`npm run build`) and sync dist to root; bump `sw.js` CACHE if shell/assets changed.
     - `docker compose up --build -d`; curl 200 + served sw.js cache + served bundle contains steer markup only in modal.
     - Browser at 390x844 and 1200x900: Planned card preview shows steer input; board cards show no steer text; `scrollWidth === clientWidth`; visible focus ring.
  5. Record command + observed result in Implementation notes.

  Files to touch (expected minimal): `monitor-tailadmin/src/views/Board.vue` (only if audit finds steer on cards), `scripts/run-kanban-sweep.py` (optional steer injection), `sw.js` (cache bump if assets change). No server/sync changes expected (already correct).

  Risks: removing steer from cards could hide useful context from users; mitigate by keeping it in modal (already). Avoid breaking mobile layout (viewport-bounded modal). Do not change card data (steer stays in board.json for modal).

  Out of scope: steer history management/editing/clearing, agent prompt/sweep scheduler redesign, non-Planned steer, tests beyond focused check, backend schema changes.
- Challenger verdict: approve (auto-sweep): ed (min-h 44px button, w-full textarea, max-h 70vh body scroll). No cheaper path beyond the plan's verification-only approach. Cheaper alternative: rely on existing STEER constant + card read; skip the optional injection step (already satisfies AC1). Questions to ask user: - none Verdict: approve
- Implementation notes: Audit of monitor-tailadmin/src (grep steer/Steer) shows steer UI only in TaskModal.vue (modal); Board.vue cards render no steer text. Persistence + agent context already wired in server.py steer_task and scripts/run-kanban-sweep.py STEER constant; optional injection skipped per challenger's cheaper path. Check: `python3 -m unittest test_steer.py -v` -> Ran 6 tests, OK.
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer
