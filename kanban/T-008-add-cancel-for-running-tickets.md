- Archived: yes
- Done at: 2026-12-03T08:28:38.391956+00:00
- First challenged by: kanban-challenger
- First challenged at: 2026-12-03T08:10:54.080456+00:00
- Picked up by: kanban-challenger
- Picked up at: 2026-12-03T08:10:54.080456+00:00
# T-008 - Add Cancel for running tickets

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain:
- Planner runs: 1
- Challenger runs: 1
- Auto rounds: 4
- Last: reviewer
- Goal: When an agent pick-up a ticket, it should be cancellable
- Acceptance criteria:
  - [ ] icon button for cancel
  - [ ] only on what is actively pickup
- Plan: (filled by Planner)
Plan:
  - Files to touch: index.html (card render), board.html if present, server.py trigger DELETE already exists.
  - Steps:
    1. Locate where a card's active pickup/trigger state is rendered (the Run/cancel control).
    2. Add an icon (x) cancel button shown only when a ticket is actively picked up (trigger set / state has owner running).
    3. Wire button to DELETE /api/tasks/<id>/trigger (existing endpoint) and resync board.
    4. Ensure button hidden for non-active cards and for Done.
  - Risks: canceling mid-run leaves partial state; rely on server hold flag; no data mutation beyond trigger clear.
  - Out of scope: canceling already-running agent process; history/audit of cancels.
  - Acceptance criteria (to-do):
    - [ ] icon button for cancel
    - [ ] only on what is actively picked up
- Challenger verdict: approve (auto-sweep): Verdict: approve
- Implementation notes: Cancel (×) icon button already present in board.html trigger badge, wired to DELETE /api/tasks/<id>/trigger (server.py clear_trigger). Shown only when t.trigger set (actively picked up); hidden otherwise and for Done (no trigger). Check: grep confirms cancelTrigger + DELETE endpoint.
- Review findings: approve (auto-sweep): igger and sets hold; button only renders inside `v-if="t.trigger"` (actively picked up), hidden otherwise and for Done. - green: `cancelTrigger(tid)` calls DELETE then resyncs board. Missing tests: none risky beyond manual UI; behavior is declarative and endpoint verified by grep. Verdict: approve
- Done: 2026-12-03 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T15:10:56.146892+00:00
