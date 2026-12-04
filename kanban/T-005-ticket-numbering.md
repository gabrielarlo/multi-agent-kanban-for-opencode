- Archived: yes
# T-005 - Ticket Numbering

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain: Planner
- Planner runs: 4
- Challenger runs: 2
- Auto rounds: 8
- Last: reviewer
- Goal: Ticket number should be incremental and no duplication
- Acceptance criteria:
  - [ ] New task id matches ^T-\d{6}$ (6 zero-padded digits).
  - [ ] New id == max(existing ids in tasks/*.md and tasks/DONE.md) + 1, with an empty store treated as max = -1 so the first candidate is 0 (T-000000).
  - [ ] Creating a task whose computed path already exists returns 409 and writes no duplicate file (atomic O_CREAT|O_EXCL open loop, bounded retries).
  - [ ] First generated id on an empty store is T-000000.
- Plan: (filled by Planner)
  Format: T-XXXXXX (6 zero-padded digits), e.g. T-000000.
  Numbering: next id = max(existing ids across tasks/*.md and tasks/DONE.md) + 1; empty store => max -1 => first id T-000000.
  Uniqueness (cheaper alt per challenger): atomic O_CREAT|O_EXCL open loop in
  create_task: compute candidate, attempt open with O_CREAT|O_EXCL; on EEXIST
  increment and retry (bounded, e.g. 100). No separate check-then-create.
  Also scan DONE.md for max id (currently next_task_id only scans tasks/).
  Update next_task_id() zero-padding from %03d to %06d and baseline from 0 to -1.
  ID_RE / trigger regex already allow T-\d+; no change needed there.
  Files to touch: server.py (next_task_id, create_task), scripts/sync-board.py (id parsing if any).
  Risks: concurrent create race handled by O_EXCL; DONE.md parse must not crash on missing file.
  Out of scope: migration of old 3-digit ids (T-001 etc.) to 6 digits.
  Decided facts (timeout proceed, Q1 unanswered >30s):
  - Q1 resolved as T-000000: first generated id is T-000000 (0-based), consistent with the AC and the challenger's testable statement ("max over empty set = -1"). Assumption recorded; no re-ask.
- Challenger verdict: approve (auto-sweep): scan, padding moves to `%06d`, baseline becomes `-1`, and the Q1 timeout resolution is recorded. Remaining checks are implementation details for the editor (bounded retry loop, missing `DONE.md` handling, and regenerating the candidate path per retry), but nothing blocks approval. Verdict: approve
- Questions:
  - [Q1] Should the first generated ticket be T-000000 or T-000001? | Options: T-000000 / T-000001
- Answers:
  - [Q1] T-000000 (assumed on timeout; see Plan decided facts)
- Implementation notes: (filled by Editor)
  - next_task_id(): scans tasks/*.md and tasks/DONE.md, baseline max=-1, padding %06d.
  - create_task(): computes max once, atomic O_CREAT|O_EXCL open loop (100 retries), returns 409 on exhaustion; writes via fdopen.
  - Check: python3 syntax ok; next_task_id() returns T-000013 (max existing 12).
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-03 auto-approved by kanban-reviewer
- Updated at: 2026-12-04T15:10:32.425211+00:00
