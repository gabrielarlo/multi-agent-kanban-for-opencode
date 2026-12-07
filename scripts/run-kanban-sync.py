#!/usr/bin/env python3
"""Run all kanban data syncs. Invoked by kanban-sync (LaunchAgent, every 60s)."""
import json, os, shutil, subprocess, sys, time

SCRIPTS = "/Volumes/PANDORA/PROJECTS/multi-agent-kanban-style-test/scripts"
MODELS = "/Volumes/PANDORA/PROJECTS/multi-agent-kanban-style-test/models.json"
OPENCODE = shutil.which("opencode") or "/opt/homebrew/bin/opencode"  # launchd PATH is minimal


def refresh_models_daily():
    """Once per calendar day, refresh models.json defaults from `opencode models`.

    The monitor container has no opencode CLI, so the model picker's live list is
    refreshed here on the host and served from the bind-mounted models.json.
    models.json's mtime is the last-refresh stamp; it holds the defaults list and
    the fallback selection only (per-project selections live in each board's
    settings.json)."""
    try:
        if time.strftime("%Y-%m-%d", time.localtime(os.stat(MODELS).st_mtime)) == time.strftime("%Y-%m-%d"):
            return
        r = subprocess.run([OPENCODE, "models"], capture_output=True, text=True, timeout=120)
        items = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
        if not items:
            print("models refresh: opencode models returned nothing")
            return
        with open(MODELS) as f:
            data = json.load(f)
        data["defaults"] = items
        data.setdefault("selected", "")
        with open(MODELS, "w") as f:
            json.dump(data, f, indent=2)
        print("models refresh: %d models" % len(items))
    except Exception as e:
        print("models refresh ERROR: %s" % e)


refresh_models_daily()
for name in ("sync-sessions.py", "sync-board.py"):
    try:
        r = subprocess.run([sys.executable, "%s/%s" % (SCRIPTS, name)],
                           capture_output=True, text=True, timeout=55)
        print(r.stdout.strip())
        if r.returncode != 0:
            print("%s FAILED: %s" % (name, r.stderr.strip()[-500:]))
    except Exception as e:
        print("%s ERROR: %s" % (name, e))
