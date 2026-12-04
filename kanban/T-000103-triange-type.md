- Archived: yes
- Timeline: [{"at": "2026-12-04T05:00:20.651415+00:00", "event": "Reached 12/12 auto rounds (needs human)"}]
- Model: opencode-go/iceman-contributor-free
# T-000103 - Triage Type

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain:
- Planner runs: 2
- Challenger runs: 2
- Auto rounds: 3
- Last: reviewer
- Picked up at: 2026-12-03T08:38:05.308487+00:00
- First challenged at: 2026-12-03T08:54:52.517936+00:00
- Done at: 2026-12-04T10:04:31.943781+00:00
- Picked up by: kanban-planner
- First challenged by: kanban-challenger
- Goal: triage each untriaged task card into FEAT / BUG / SPIKE via planner-only Laya/Jev classification
- Acceptance criteria:
  - [x] only for no type yet
  - [x] planner only can trigger
  - [x] use laya/jev
- Plan: (filled by Planner)
- Challenger verdict: approve (auto-sweep): Verdict: approve
- Implementation notes: Implemented triage Type (FEAT/BUG/SPIKE) per approved plan. Schema: added `- Type:` to `AGENTS.md` template and `server.py` create_task; `scripts/sync-board.py` parses `Type` and returns `type` (empty default); backfilled empty `- Type:` on existing T-*.md cards (no values assigned). Planner-only guard: added `scripts/triage.py` with `can_triage`/`apply_type` (planner-only, no re-triage when already FEAT/BUG/SPIKE) and `classify` (Laya-first, Jev fallback on unavailable/<0.60, higher confidence wins, <0.60 returns no guess). Updated `kanban-planner.md` with planner-only triage duty. UI: added compact Type badge in `board.html` card header + preview (TYPE_COLOR, shrink-0, flex-wrap, truncation-safe). Bumped sw.js cache to kanban-v49; rebuilt docker compose.
  - Deterministic check: `python3 -m unittest test_triage.py -v` (cwd /Volumes/PANDORA/PROJECTS/multi-agent-kanban-style-test) -> exit 0, `Ran 10 tests in 0.006s OK` (parse type empty/value, no re-triage for FEAT/BUG/SPIKE, planner-only apply, non-planner blocked, Laya-first high conf, Jev fallback low/unavailable, below-threshold none, higher-confidence wins).
  - UI verify (browser MCP unavailable, Playwright fallback): http://localhost:8080/board.html after docker rebuild (curl 200, sw.js has kanban-v49, board.html has TYPE_COLOR). At 390x844: `document.documentElement.scrollWidth===clientWidth` -> 390===390 ok; temp FEAT badge visible, not overflowing card (badge right 215.16 <= card right 367), no page overflow; badge count 1. At 1200x900: `scrollWidth===clientWidth` -> 1200===1200 ok; badge visible, not overflowing card. Temp Type reverted before finalizing.
- Review findings: approve (auto-sweep): js` cache is `kanban-v51` now (later bumps), while implementation notes cite v49; no AC impact. ## Missing tests - None for stated risky paths (no-retriage, planner-only guard, Laya/Jev fallback/confidence threshold) are already covered by `test_triage.py`. ## Delegated to - None Verdict: approve
- Done: 2026-12-04 auto-approved by kanban-reviewer

## Plan

Goal: triage each task card into a Type of FEAT / BUG / SPIKE, only when the card has no Type yet, only the planner may trigger it, and classification uses Laya (Jev fallback).

### Challenger must-fix addressed
- **Mobile-first verification (addressed):** Step 5 includes browser/UI verification at 390x844 and 1200x900 using browser MCP first (Playwright fallback): assert `document.documentElement.scrollWidth === clientWidth` at 390x844, confirm Type badge renders without horizontal scroll, and confirm long Type/title text truncates/wraps safely (no overflow). Record observed result in implementation notes.
- **Deterministic check command for guards/classification path (addressed):** Step 4 names the exact command: `python3 -m unittest test_triage.py -v`. This test file covers: no re-triage when `Type:` already set, planner-only trigger/ownership path, Laya-first classification with Jev fallback on low confidence/unavailable, and card/template parsing of Type.

### Scope
- Add an optional `- Type:` header field to task cards (allowed values: empty, `FEAT`, `BUG`, `SPIKE`). Default empty; no type beyond these three.
- Planner triage runs only during a planner pickup/run on a card whose `Type:` is empty. If Type is already set, skip (idempotent, no re-triage).
- Classification: call `tools.laya.decide` first (choice: FEAT/BUG/SPIKE) using goal + acceptance criteria + title as input. Accept at confidence >= 0.60; if Laya unavailable or < 0.60, fallback to Jev (`jev_decide`/`jev_classify`) and take higher-confidence result. If still < 0.60, append a planner question / escalate per Laya-first rule; do not guess.
- Only planner path may set/write Type. Challenger/editor/reviewer/sweep auto-advance must not set or change Type.
- Surface Type as a compact badge on board cards; badge must be mobile-safe.

### Steps
1. **Card schema/template**
   - Add `- Type:` to task card header template in `AGENTS.md` and to `server.py create_task` generated card lines (empty default).
   - Add `Type` parsing in `scripts/sync-board.py parse()` and include `type` in returned task object; preserve existing fields.
   - Backfill existing `tasks/T-*.md` missing `Type:` with empty `- Type:` (no value) so schema is consistent; do not assign types to existing cards.

2. **Planner-only triage guard**
   - Implement triage in planner flow only (planner agent behavior / planner-owned path). Guard: `if type already set: skip`. Guard: only planner invokes classification write.
   - Record classification evidence in plan/implementation notes when implemented (Laya/Jev result, confidence, chosen Type).

3. **Board UI badge (mobile-first)**
   - In `board.html`, render a small Type badge near task id/model when `t.type` is present. Use compact styling (`inline-flex`, `shrink-0`, truncation-safe, no fixed width causing overflow).
   - Mobile behavior: badge wraps within existing flex-wrap header row; no horizontal scroll at 390px. Long labels/content around badge must truncate (`truncate`, `min-w-0`) as needed.

4. **Deterministic checks (guards/classification path)**
   - Add `test_triage.py` (unittest) covering:
     - parse/sync includes `type` and empty default;
     - no re-triage when Type already FEAT/BUG/SPIKE;
     - planner-only path can set Type; non-planner paths do not mutate Type;
     - classification path uses Laya-first and Jev fallback decision logic (mocked tool responses).
   - **Deterministic check command:** `python3 -m unittest test_triage.py -v`

5. **Mobile-first UI verification (required)**
   - Rebuild/reload as needed for static board files per local ship checklist.
   - Browser/UI verification using **browser MCP first**, Playwright fallback only if unavailable.
   - Viewports: **390x844** and **1200x900**.
   - At 390x844 assert: `document.documentElement.scrollWidth === clientWidth` (no horizontal scroll), Type badge visible and not overflowing card, long title/goal/type-adjacent content truncates/wraps without pushing layout.
   - At 1200x900 assert: badge renders correctly in desktop card layout.
   - Capture observed evidence (command/result or screenshot/check output) in Implementation notes.

### Files to touch
- `AGENTS.md` - add `Type:` to task card header template.
- `server.py` - include `- Type:` in `create_task` template; preserve on edits if needed.
- `scripts/sync-board.py` - parse `Type` field, expose `type` in task JSON.
- `board.html` - render Type badge; mobile-safe classes.
- `tasks/T-*.md` - add empty `Type:` line where missing (schema backfill only; no value assignment).
- `test_triage.py` - deterministic guard/classification tests.

### Risks
- **Misclassification:** low confidence or unavailable Laya/Jev could mislabel. Mitigation: confidence threshold, Jev fallback, escalate/ask user below 0.60; no silent guess.
- **Guard bypass:** another agent/path writes Type. Mitigation: explicit planner-only guard and tests asserting non-planner paths do not mutate Type.
- **Mobile overflow:** badge adds width. Mitigation: shrink-0/flex-wrap/truncate, 390x844 scrollWidth check.
- **Schema drift:** old cards missing Type. Mitigation: sync parser defaults empty; backfill empty field.

### Out of scope
- No auto-triage by sweep; only on planner run.
- No re-classification of already-typed cards.
- No new types beyond FEAT/BUG/SPIKE.
- No changes to challenger/editor/reviewer behavior beyond ensuring they do not set Type.

### Acceptance criteria mapping
- [ ] only for no type yet - Steps 1,2,4; guard + idempotent skip test.
- [ ] planner only can trigger - Steps 2,4; planner-only path + negative tests.
- [ ] use laya/jev - Steps 2,4; Laya-first, Jev fallback, confidence handling.

- Updated at: 2026-12-04T15:11:13.365966+00:00
- Steer: proceed
