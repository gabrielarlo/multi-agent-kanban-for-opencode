# Multi-Agent Kanban Monitor

![Multi-Agent Kanban Monitor board](docs/screenshot.png)

A small Kanban-style monitor for testing multi-agent task handoffs. This monitor is tailored to OpenCode.

## Board

Tasks move through six columns, each owned by one agent:

Backlog -> Planned -> Challenged -> In Progress -> Review -> Done

Handoff chain: Planner -> Plan Challenger -> Editor (Coder) -> Reviewer. A task never skips a column.

## Quick start

Docker (recommended):

```bash
docker compose up --build -d
# open http://localhost:8080
```

Without Docker:

```bash
python3 -m http.server 8080
# open http://localhost:8080
```

## Built for OpenCode

This monitor and its four agents are tailored to OpenCode:

- **Project-scoped subagents:** agents live under `~/.config/opencode/agents/` and are invoked as OpenCode subagents.
- **OpenCode session sync:** `sessions.json` is synced from the local OpenCode session DB.
- **Trigger dispatch:** cards are dispatched through OpenCode subagent calls from `- Trigger:` flags.

For full conventions, agent roles, and board rules, see [AGENTS.md](AGENTS.md).

**License:** [MIT](LICENSE)

## Sync

`POST /api/tasks/<id>/sync` publishes a `Done` ticket into a registered project's `specs.md`:

- Allowed only when the task state is `Done`.
- Upserts a `## T-XXX - <title>` section (full card body) keyed by ticket id: adds if missing, replaces if present.
- Marks the card `Archived: yes`, then resyncs `board.json`.

## Monitor (TailAdmin scaffold)

A Vue 3 + Tailwind + Vite scaffold lives in `monitor-tailadmin/`. It proxies `/api` to the existing Python backend on port 8080.

- Dev: `cd monitor-tailadmin && npm install && npm run dev` (http://localhost:5173)
- Build: `npm run build` -> `dist/`
- The original monitor (Docker + `server.py`) remains the production entry point until the scaffold reaches feature parity.
