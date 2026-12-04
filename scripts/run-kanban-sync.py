#!/usr/bin/env python3
"""Run all kanban data syncs. Invoked by kanban-sync (LaunchAgent, every 60s)."""
import subprocess, sys

SCRIPTS = "/Volumes/PANDORA/PROJECTS/multi-agent-kanban-style-test/scripts"
for name in ("sync-sessions.py", "sync-board.py"):
    try:
        r = subprocess.run([sys.executable, "%s/%s" % (SCRIPTS, name)],
                           capture_output=True, text=True, timeout=55)
        print(r.stdout.strip())
        if r.returncode != 0:
            print("%s FAILED: %s" % (name, r.stderr.strip()[-500:]))
    except Exception as e:
        print("%s ERROR: %s" % (name, e))
