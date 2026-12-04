#!/usr/bin/env python3
"""Regenerate sessions.json from real OpenCode sessions.

Reads ~/.local/share/opencode/opencode.db (session_v2, read-only) and writes
sessions.json grouped by project directory basename, most-recent-first.

Active = updated within the last N days (default 7). Caps: 5 sessions per
project, 30 total. Run: python3 scripts/sync-sessions.py [--days N]
"""
import json, os, sqlite3, sys, hashlib
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sessions.json")
DB = os.path.expanduser("~/.local/share/opencode/opencode.db")
KANBAN_DIR = "/Volumes/PANDORA/PROJECTS/multi-agent-kanban-style-test"
DAYS = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 7

PALETTE = ["#8b7bb8", "#8a5a2b", "#b0578a", "#4a9a8b", "#4a6fa5",
           "#7a9a4a", "#b0763a", "#5a8ab0", "#9a5a7a", "#5a9a7a"]

def color_for(pid):
    h = int(hashlib.md5(pid.encode()).hexdigest()[:8], 16)
    return PALETTE[h % len(PALETTE)]

def project_id(directory):
    d = directory.rstrip("/")
    if "workspace-data/super-agent/work/" in d:
        return "super-agent"
    if "/worktree/" in d:
        # .../worktree/<hash>/<branch> -> use branch
        return d.split("/")[-1] or "worktree"
    base = os.path.basename(d)
    if d in ("/Users/ninecloud", "~"):
        return "home"
    return base or d

con = sqlite3.connect("file:%s?immutable=1" % DB, uri=True)
con.row_factory = sqlite3.Row
cutoff_ms = int((datetime.now(timezone.utc).timestamp() - DAYS * 86400) * 1000)
rows = con.execute(
    "SELECT id, directory, title, time_updated FROM session_v2 "
    "WHERE time_updated >= ? ORDER BY time_updated DESC LIMIT 200",
    (cutoff_ms,)).fetchall()
con.close()

groups = {}
order = []
for r in rows:
    pid = project_id(r["directory"])
    if pid not in groups:
        groups[pid] = {"id": pid, "name": pid, "color": color_for(pid),
                       "sessions": [], "latest": 0}
        order.append(pid)
    g = groups[pid]
    if len(g["sessions"]) >= 5:
        continue
    title = r["title"] or "(untitled)"
    g["sessions"].append({
        "id": r["id"], "icon": (pid[0].upper() if pid else "?"),
        "title": title,
        "updated": datetime.fromtimestamp(r["time_updated"] / 1000,
                                          tz=timezone.utc).isoformat()})
    g["latest"] = max(g["latest"], r["time_updated"])

# most-recently-active project first; cap 30 sessions total
order.sort(key=lambda p: groups[p]["latest"], reverse=True)
projects, total = [], 0
for pid in order:
    g = groups[pid]
    if total >= 30:
        break
    if g["sessions"]:
        if pid == os.path.basename(KANBAN_DIR):
            g["board"] = "kanban/board.json"
        del g["latest"]
        projects.append(g)
        total += len(g["sessions"])

with open(OUT, "w") as f:
    json.dump({"updated": datetime.now(timezone.utc).isoformat(),
               "projects": projects}, f, indent=2)
print("wrote", OUT, "with", len(projects), "projects,", total, "sessions")
