- Archived: yes
- Done at: 2026-12-03T08:14:57.026598+00:00
- First challenged by: kanban-challenger
- First challenged at: 2026-12-03T07:45:20.198695+00:00
- Picked up by: kanban-challenger
- Picked up at: 2026-12-03T07:45:20.198695+00:00
# T-006 - Queueing Feature

- State: Done
- Type:
- Trigger:
- Hold: 
- Owner chain: Planner -> Challenger -> Editor -> Reviewer
- Planner runs: 4
- Challenger runs: 2
- Auto rounds: 10
- Last: reviewer
- Goal: Queue all requests so "Run <agent>" enqueues work and agents drain their queue one task at a time per project
- Acceptance criteria:
  - [ ] Run <agent> on a card enqueues a queue entry (project, agent, task); if the target agent is idle it dispatches immediately, otherwise the card shows a queued state; no duplicate entry exists for the same (project, agent, task) while one is pending
  - [ ] A queue consumer (sweep) dispatches at most one task per (project, agent) at a time; an agent marked "working" is not given a second task until it returns to idle
  - [ ] Queued items persist in tasks/queue.json and survive server restart; previously queued items remain consumable after restart
  - [ ] Queue ordering is FIFO per (project, agent); a later-enqueued item for a busy agent waits behind earlier ones
  - [ ] A queued run can be cancelled (entry removed/marked cancelled) and is never dispatched
  - [ ] Unit tests for the queue module cover enqueue, duplicate guard, FIFO order, one-at-a-time cap, cancel, and persistence reload
- Plan:
  0. Reality check: this repo IS the kanban monitor (server.py, board.html, scripts/). The queueing feature lives in the trigger/scheduling layer; no separate app.
  0b. Revision notes vs challenger verdict (revise): M1 contradictory no-dispatch assumption removed, POST does an idle check with a detached-worker immediate path; M2 single source of truth adopted (queue drives dispatch, card Trigger is display-only mirror); M3 per-idle-agent dispatch replaces one-per-sweep plus global lock; M4 mark_done/mark_failed on both exit paths plus startup reconcile with attempts cap; M5 cancel clears queue entry AND card Trigger, running items reject cancel with 409; M6 dequeue_next(agent, project) both required, FIFO per pair; nit: fcntl LOCK_EX inside QueueStore replaces the separate lock-file idea.
   - M7 (challenger revise): board.json is read/written OUTSIDE the QueueStore lock. The authoritative one-at-a-time cap is the existence of a `running` item for the pair inside the store lock (peek_next/claim both enforce it under LOCK_EX). board agent status is an ADVISORY pre-filter only (fast path to skip dispatch); it must never be treated as the cap, and a stale/missing board status cannot allow a second dispatch because claim() CAS fails. Document this in queue.py docstring and in server.py dispatch comments to avoid TOCTOU surprises. M7 (challenger must-fix): authoritative one-at-a-time cap is the `running` item for the (project, agent) pair inside queue.json, enforced under the fcntl lock; board.json agent status is an advisory pre-filter only (used to decide which agents to iterate in the sweep), never the source of truth for the cap, so a stale board status cannot cause a second dispatch (no TOCTOU). Documented in steps 1 and 5.
  1. Add queue.py (new): file-backed FIFO queue for agent runs.
     - QueueItem: id (Q-000001), project, agent, task, enqueuedAt, attempts (default 0), status (queued|running|done|cancelled|failed).
     - QueueStore(path=tasks/queue.json): load/save with fcntl LOCK_EX around every read-modify-write plus atomic temp-file rename on write (no separate lock file); all mutating methods run inside the lock.
     - enqueue(project, agent, task): duplicate guard (no second queued|running entry for same project+agent+task; returns existing id with deduped flag). Persists next_seq for Q-ids.
     - peek_next(agent, project): first queued item for the pair in (enqueuedAt, seq) order, or None when a running item exists for the same pair (the one-at-a-time cap) or none queued. Both args required (no cross-project default). Authoritative cap = presence of a `running` item for the pair inside queue.json under the lock; board.json status is NOT consulted here (advisory only at the sweep layer).
     - claim(qid): atomic CAS queued->running plus attempts+=1; fails (returns None) unless status is queued. Workers claim at startup; whoever loses exits quietly.
     - cancel(qid): queued->cancelled; raises QueueError on running (callers surface HTTP 409); unknown id raises KeyError.
     - mark_done(qid) / mark_failed(qid, reason): terminal transitions only from running.
     - list_queue(project=None, agent=None, status=None) filters; reconcile(running_agents:set of (project, agent) with live workers): for each running item whose pair is NOT live: attempts+=1; attempts>3 -> failed, else back to queued (requeue). Returns action list for logging.
     - Concurrency cap enforced inside peek_next/claim under the same lock (no TOCTOU between check and claim).
  2. Add test_queue.py (new): unittest (stdlib only) covering enqueue, duplicate guard (incl. running duplicates), FIFO order per (project, agent) incl. a two-project same-agent ordering test, one-at-a-time cap, cancel queued ok, cancel running raises, cancel unknown raises, reconcile requeues stale running, reconcile fails after 3 attempts, claim CAS (second claim fails), and persistence reload. Check: python3 -m unittest test_queue -v exits 0.
  3. server.py: add QUEUE_FILE path + PROJECT_ID = basename(repo root). Change POST /api/tasks/<id>/trigger to: validate (existing) -> enqueue(PROJECT_ID, agent, task) -> set card Trigger display (badge + cancel target) -> idle check: board.json agents is an advisory pre-filter; the authoritative check is "no running item for the pair" under the store lock (peek/claim gate). If both say idle, spawn detached worker `run-kanban-sweep.py --qid <qid>` (Popen, start_new_session, DEVNULL) and report {queued, immediate:true, qid}, else {queued, immediate:false, qid}. Duplicate enqueue returns {queued:false, deduped:true, qid:existing} without spawning. Add GET /api/queue (filters: project, agent, status) returning items plus per-pair running counts. Add DELETE /api/queue/<qid>: running -> 409 with message (completes on its own); queued -> cancel + clear card Trigger display only if no other active (queued|running) item references that task. Change DELETE /api/tasks/<id>/trigger (x button): cancel all queued items for (task, agent-from-trigger-line); if any running item exists for that task -> 409; clear card Trigger display; resync board after changes.
  4. board.html (minimal): agent panel shows queued count per agent from GET /api/queue; Run button unchanged (still calls trigger, now enqueuing).
  5. scripts/kanban-sweep.py + run-kanban-sweep.py: drop the global /tmp lock serialization and the one-dispatch-per-sweep rule (both contradict parallel agents). Sweep loop per invocation: reconcile(board live agent set) -> for each known agent, treat board status != working as an advisory pre-filter (skip only when board says working); peek_next(agent, PROJECT_ID) is the authoritative gate and returns None if a `running` item already exists for the pair under the lock, so a stale board status cannot cause a double dispatch. If peek_next returns an item, spawn detached worker `run-kanban-sweep.py --qid <qid>` (no waiting; cap holds via peek_next + claim CAS). Worker --qid mode: load item; if status != queued, exit quietly ("already handled"); claim(qid) or exit quietly on CAS loss; mark agent working + pickup transfer (existing); run agent (existing prompts/modes); apply verdict (existing appliers); mark_done on success, mark_failed(reason) on nonzero exit/timeout/exception (finally block); clear card Trigger display iff no other active items reference the task; resync board. State/agent mismatch at dispatch (existing EXPECTED map): mark item failed with reason, clear display, log. One-time adoption: any card carrying a Trigger display value with no matching queued|running item gets one enqueued (covers legacy flags), then normal flow applies.
  6. Smoke check: enqueue two tasks for same agent, run sweep, confirm only the first dispatches until it completes (second stays queued); kill -9 a worker mid-run, confirm next sweep reconciles it to queued (attempts=1) and redispatches; cancel a queued item via API and confirm badge clears; cancel a running item and confirm 409; two-project FIFO ordering via unit test plus one live check; immediate path: POST with idle agent spawns a worker within seconds (log shows dispatch), POST with busy agent stays queued; verify queue.json survives a server restart.
  Assumptions (decided defaults if the questions below go unanswered past the grace period):
     - Run enqueues and, if the agent is idle with no running item for the pair, dispatches immediately via a detached worker; otherwise the sweep picks it up (user-confirmed Q1).
     - Queue persists in tasks/queue.json (file-backed), not in memory (user-confirmed Q2).
     - One in-flight task per (project, agent); ALL agents (planner, challenger, editor, reviewer) may run in parallel, each taking one ticket at a time (user-confirmed Q3); no global sweep lock (fcntl inside QueueStore).
     - Cancel removes the queue entry (+ clears card Trigger display when no other active items reference the task); cancelling a running item returns 409.
  Files to touch: queue.py (new), test_queue.py (new), server.py, board.html, scripts/kanban-sweep.py, scripts/run-kanban-sweep.py.
  Risks: parallel headless agents contend for local models/CPU (operational note: watch load; per-(project,agent) cap is the only throttle); multiple projects share one queue namespace but peek/dequeue are always per (project, agent); card Trigger is display-only mirror (single source of truth is queue.json + board agents status), so no dual-channel drift.
  Out of scope: real-time push/websocket updates, queue visualization beyond a per-agent count, retries/backoff beyond reconcile attempts (3 then failed), priority levels.
- Questions:
  - [Q1] Should "Run <agent>" enqueue and let the sweep dispatch when the agent is idle, or also dispatch immediately if the agent is idle? | Options: enqueue only, sweep dispatches (Recommended) / dispatch immediately if idle else queue
  - [Q2] Should the queue persist across server restarts? | Options: file-backed tasks/queue.json (Recommended) / in-memory only
  - [Q3] Concurrency scope for "one task at a time"? | Options: one per (project, agent), serialized by sweep (Recommended) / allow parallel agents across projects
- Challenger verdict: approve (auto-sweep): Verdict: approve
- Implementation notes: Added test_queue.py covering enqueue, duplicate guard (queued+running), FIFO per pair (incl. two-project), one-at-a-time cap, cancel queued/running/unknown, claim CAS, reconcile requeue+fail-after-cap, persistence reload. queue.py already present. Check: `python3 -m unittest test_queue -v` -> 13 tests OK.
- Review findings: approve (auto-sweep): Verdict: approve
- Done: 2026-12-03 auto-approved by kanban-reviewer
- Answers:

  - [Q1] dispatch immediately if idle else queue
  - [Q2] queue.json (Recommended)
  - [Q3] allow all agents (planner, challenger, editor, reviewer) to run in parallel but each should take i ticket only
- Updated at: 2026-12-04T15:10:39.896533+00:00
