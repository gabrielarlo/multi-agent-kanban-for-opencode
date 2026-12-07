# Multi-Agent Kanban Test — AGENTS.md

This directory exists to test a **Kanban-style multi-agent workflow**. No production code lives here yet; the value is in exercising the agent handoffs and the board state. Keep changes small, observable, and reversible.

## Purpose

Validate that a small set of specialized agents can move a task through a Kanban board end to end:

Backlog -> Planned -> Challenged -> In Progress -> Review -> Done

Each column is owned by exactly one agent (below). Handoffs are explicit: an agent only acts on tasks in its own column and only moves a task forward after its gate passes.

## Board Columns (Kanban States)

| # | Column | Owner | Entry gate | Exit gate |
|---|--------|-------|------------|-----------|
| 1 | Backlog | (human / intake) | a goal or idea is captured | planner picks it up |
| 2 | Planned | Planner | backlog item selected | plan + to-do written |
| 3 | Challenged | Plan Challenger | plan exists | approve / revise / block verdict |
| 4 | In Progress | Editor (Coder) | plan approved | implementation done, self-checked |
| 5 | Review | Reviewer | implementation submitted | approve or send-back with findings |
| 6 | Done | (board) | reviewer approved | archived in Done list |

A task never skips a column. A block verdict returns the task to Planned with the challenger's notes attached.

## Agents

### 1. Planner
- Reads: Backlog items (a one-line goal is enough).
- Does: breaks the goal into a concrete plan + a to-do list (acceptance criteria, files to touch, risks, out-of-scope).
- Writes: the plan into the task card; moves the task to Planned.
- Must not: implement anything, or challenge its own plan.

### 2. Plan Challenger
- Reads: only tasks in Planned for the current project directory (cards under `kanban/`).
- Does: finds gaps, risks, cheaper paths; verifies every acceptance criterion has a mapped step; checks scope against the original goal.
- Verdict: approve (move to Challenged), revise (back to Planned with must-fix list, one re-audit max), or block (back to Planned, escalate to user).
- Must not: edit code or rewrite the plan itself; it only reports.

### 3. Editor (Coder)
- Reads: Challenged tasks with an approve verdict.
- Does: implements the plan with the smallest change that works; updates callers/tests/fixtures the change breaks; runs the smallest deterministic check.
- Writes: implementation + check evidence; moves the task to Review.
- Must not: self-approve; never marks a task Done.

### 4. Reviewer
- Reads: tasks in Review.
- Does: verifies acceptance criteria, runs scope-matched checks (entry point reachable, gates behave, authorization, real effect, affected scope), reports findings by severity.
- Verdict: approve (move to Done) or send-back (to Planned for replanning).
- Must not: edit code; only reports.

### 5. Done list
- Tasks approved by the Reviewer are appended to the Done list with: id, title, date, owner chain, and a one-line outcome. No task is added here without reviewer approval.

## Prompt review (mandatory)

After completing any user-requested work, spawn the `prompt-reviewer` subagent with the user's original prompt and a one-line summary of what was done. Wait for its verdict; address gaps before declaring done. Skip only for trivial single-line reads/diagnostics.

Defined in `~/.config/opencode/agents/` (global scope: each agent runs in the requesting project's working directory and follows that project's `AGENTS.md` + `kanban/` cards):

- `kanban-planner` — Planner
- `kanban-challenger` — Plan Challenger
- `kanban-editor` — Editor (Coder)
- `kanban-reviewer` — Reviewer

Invoke via the `subagent` tool with `agent: <id>`.

## Adding work + running agents (board UI)

- **Add button** (board header): creates a Backlog task card via `POST /api/tasks`.
- **Run button** (on each card): flags the card for the agent owning the next gate via `POST /api/tasks/<id>/trigger?project=<pid>` (stored as `- Trigger:` in the card; × cancels it). The web UI cannot invoke subagents: the dispatcher (main agent, or you in OpenCode) polls for `- Trigger:` flags and spawns the flagged agent with the task id (e.g. `subagent agent:kanban-planner` + `T-001`) and clears the flag on dispatch (`DELETE /api/tasks/<id>/trigger?project=<pid>`). Pickup transfers the card into the agent's working column (planner: Backlog->Planned, challenger: Planned->Challenged, editor: Challenged->In Progress) so progress is tracked on the board; revise/block verdicts move it back to Planned. Agent prompts honor `- Trigger:` as their run request.
- These agents are global: they run in any project directory that follows this board convention (`AGENTS.md` + `kanban/` cards).
- **Every registered project is fully managed.** `?project=<pid>` (absent = local board) scopes all mutations (queue, steer, answers, add, delete, sync, archive, edit) to that project's `kanban/`; `POST /api/projects` and the first board view auto-initialize `kanban/` (seeded `board.json` + `DONE.md`) even for empty directories. There is no read-only mode: each project monitors its own kanban and runs the agents.

## Automated legs (no manual trigger needed)

- **Queue only: agents run only queued tasks tagged for them.** LaunchAgent `com.user.kanban-sweep` runs `scripts/kanban-sweep` every 30s (wrappers live in `~/Library/Kanban/bin/` because launchd jobs must exec from the boot volume; they must call `/opt/homebrew/bin/python3` - Xcode's `/usr/bin/python3` cannot open files on /Volumes/PANDORA). Each tick iterates every registered project with a `kanban/` dir (local board first): at most one task per agent per project, one agent per task, so planner/challenger/editor/reviewer run different tasks in parallel (per-project + per-agent + per-task locks; a busy agent or busy task is skipped and retried next tick). Queue = `- Trigger: <agent>` + `- Queued at: <ISO8601>`; dispatch is FIFO by Queued at (timed-out question cards deprioritized so the agent takes other queued tasks first). Normal completion retags to the next agent and stays queued (Backlog+planner -> Planned/challenger; challenger approve -> Challenged/editor; challenger revise-block -> Planned/planner; editor -> Review/reviewer; reviewer send-back -> Planned/planner). Queue tag clears only on 12/12 auto rounds (needs human), manual Cancel agent request (sets Hold), or ticket Done. Manual Run stamps Queued at and releases Hold.
- Cancel (x icon) clears the request and holds auto-request for that agent; a manual Run releases the hold. At the 12-round cap the card shows `needs human` and the sweep stands down.
- Handoffs carry visible feedback: challenger verdicts and review findings render on the card, plus `Last` actor and auto-round count.
- Reviewer `send-back` returns the card to **Planned** for replanning. Counters (`Planner/Challenger/Auto rounds`, `Last`, `Hold`) are kept by the runner/server, never by the agents. Dead `working` badges (run died holding no lock) are auto-reaped to idle on the next sweep tick (host side, which owns the lock files); board reads only reap provably stale locks, never a lock they cannot see (server runs in a container with its own `/tmp`). Live runs are never touched.

## Planner questions (user clarification loop)

- The planner may reshape any plan, and must NOT guess on material unknowns: it appends `- Questions:` entries (`- [Qn] text | Options: a / b`) to the card instead of stalling. Every `- [Qn]` entry must end with `?` and need a human answer; never use `- Questions:` for traceability notes, scope confirmations, or AC-to-step mappings (those belong in the plan body). The challenger's `Questions to ask user:` section is parsed into the same pipeline by the runner (strict format in its prompt).
- The board renders unanswered questions as a small form (radio options + free text, per a2ui's describe-don't-render principle; no A2UI protocol integration exists in this setup). Submitting posts to `POST /api/tasks/<id>/answers`, records `- Answers:`, and auto-triggers the planner to incorporate them.
- Cards with unanswered questions pause auto-advance for 30s (manual Run still works); past that the planner proceeds on best judgment, records assumptions as decided facts, and the loop continues. A waiting card never blocks other cards.

## Task Card Format

Each task is one markdown file under kanban/ (create the folder on first use): kanban/<id>-<slug>.md

Header template:

    # T-001 — Short title

    - State: Backlog | Planned | Challenged | In Progress | Review | Done
    - Type:
    - Owner chain: Planner -> Challenger -> Editor -> Reviewer
    - Goal: one sentence
    - Blocked by:
    - Acceptance criteria:
      - [ ] ...
    - Agent error: (optional, latest run only) {"agent":"...","kind":"exit N|timeout","message":"...","at":"...","rateLimited":false,"retryAt":null} — cleared on next successful run
    - Plan: (filled by Planner)
    - Challenger verdict: (filled by Challenger)
    - Implementation notes: (filled by Editor)
    - Review findings: (filled by Reviewer)
    - Done: (date + outcome, filled on Done)

State changes are edits to the State: line only; keep history in the body, never delete prior notes.

## Specs (semantic knowledge, specs-first)

Before planning or implementing, read in order, skipping anything not present:
1. `specs.md` in the project directory if present (Done-ticket semantic onboarding, upserted by `POST /api/tasks/<id>/sync`).
2. `openspec/specs/` and `openspec/changes/` if present (spec deltas and active proposals).
3. `.opencode/skills/openspec-*` if present (propose/apply/archive workflow).
Record one line in the card (plan or implementation notes): `Specs read: specs.md present|absent, openspec present|absent, skill <name>|none`.

## Conventions

- **Component consistency:** reusable UI controls (icon buttons, toggles, action buttons) must match the existing house padding/sizing, e.g. `px-1.5 py-0 min-h-[24px] min-w-[32px]` for icon buttons and `min-h-[44px]` for full-width actions, so new controls line up with the preview/delete/edit buttons. Do not invent new padding scales.

- One goal, one task. Do not split a goal into parallel tasks unless the user asks.
- **Test tickets use the `TEST` prefix.** Any scratch/verification ticket gets `TEST-` ids (set `ticketPrefix` to `TEST` for that run) so it lives in its own number sequence and never inflates or reorders real tickets. Remove the card (and resync) when the check is done; never hand-craft a high id like `T-999999`.
- No worktree creation on your own initiative; edit in place in this directory.
- Commits only on explicit request in that turn.
- Verification before success: every implementation carries its check command + observed result.
- Mobile-first UI gate applies to any UI change (see global AGENTS.md section 6).
- Keep this file and the board in sync: when an agent role or column changes, update here in the same turn.

## Monitoring UI

> **Built for OpenCode:** this monitor and its four agents are tailored to OpenCode. Agents are global subagents under `~/.config/opencode/agents/`, `sessions.json` is synced from the local OpenCode session DB, and cards are dispatched through OpenCode subagent calls from `- Trigger:` flags. See [README.md](README.md) for a quick start.

Project page `index.html` and board page `board.html` are Vue 3 apps (global build vendored at `vendor/`, no build step) with a PWA shell (`manifest.webmanifest` + `sw.js`; offline shows the last cached view; bump the `CACHE` version in `sw.js` on every shell change so clients fetch the new shell). It shows board cards plus a sessions sidebar. Rule: **1 directory = 1 project**. `projects.json` is the **manual** project registry (1 directory = 1 project; add via the **Add project** button in the UI or by editing the file; `POST /api/projects` creates the directory under `/Volumes/PANDORA/PROJECTS` when missing and rejects duplicates; `DELETE /api/projects/<id>` (× button with confirm dialog) removes the entry only, never the directory); `sessions.json` + `kanban/board.json` are **automatic** (LaunchAgent `com.user.kanban-sync` runs `scripts/kanban-sync` every 30s: `sync-sessions.py` reads real OpenCode sessions from the local DB, `sync-board.py` rebuilds the board). Compose bind-mounts the files, so the UI refreshes with no rebuild and no manual edits. Run (Docker): `docker compose up --build -d` then open http://localhost:8080 (or `http://kanban-monitor.<project>.orb.local` under OrbStack). Alt (no Docker): `python3 -m http.server 8080`. Shows columns, task cards, agent status (idle/working) and the task each agent is on.

## Local guideline: auto-rebuild (ship checklist, all steps mandatory)

After ANY change to `index.html`, `board.html`, `sw.js`, `*.json`, `Dockerfile`, or `docker-compose.yml`:

0. Shell changed (`index.html`, `board.html`, `sw.js`, icons, vendor)? Bump the `CACHE` version in `sw.js` FIRST (e.g. `kanban-v32` -> `kanban-v33`). Skip only when the edit touched nothing the browser caches. A rebuild without a bump ships invisible changes.
1. Run `docker compose up --build -d` in this directory (content files are also bind-mounted live, but rebuild to stay safe).
2. Verify with `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` (expect 200) plus a content check (e.g. `curl -s http://localhost:8080/sessions.json`) AND confirm the served bytes contain the change (e.g. `curl -s http://localhost:8080/sw.js | grep <new-cache>`, `grep` the new markup). A 200 alone is not proof.
3. Never report UI work as done while the container serves stale content: hard-refresh the browser tab before claiming done.
4. Server health gate: before reporting any work done, confirm `docker compose ps` shows the service healthy and `curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/` returns 200. If the container is down or unhealthy, run `docker compose up -d` and re-check.
4. New static file added? Add it to the `COPY` line in `Dockerfile` first, then rebuild.

## Done List

Maintained in kanban/DONE.md (append-only). Format:

    - T-001 — Short title — done YYYY-MM-DD — chain: Planner/Challenger/Editor/Reviewer — outcome one line

## What this directory is NOT

- Not a production app. No Dockerfile, no compose, no deploy target required.
- Not a place to invent new agents beyond the five above without updating this file first.
