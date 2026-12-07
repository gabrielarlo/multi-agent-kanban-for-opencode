#!/usr/bin/env python3
"""Prune synced archived tickets past retention (LaunchAgent, every 30s).

For every managed board (local + registered projects): delete archived
Done cards that are synced to specs.md and older than
kanban/settings.json syncedRetentionDays (default 90). Resyncs boards
that lost cards. Prints one JSON line.
"""
import glob
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from server import load_board_settings, record_deleted_archived, resync_board  # noqa: E402

HOST_PREFIX = "/Volumes/PANDORA/PROJECTS"
PROJECTS_ROOT = os.environ.get("PROJECTS_ROOT", "/projects")


def project_boards():
    out = []
    try:
        with open(os.path.join(ROOT, "projects.json")) as f:
            projects = json.load(f).get("projects", [])
    except (OSError, ValueError):
        projects = []
    seen = set()
    for p in projects:
        pid = p.get("id") or ""
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", pid):
            continue
        directory = p.get("directory") or ""
        if directory.startswith(HOST_PREFIX) and os.path.isdir(PROJECTS_ROOT):
            directory = os.path.join(
                PROJECTS_ROOT, directory[len(HOST_PREFIX):].lstrip("/"))
        kdir = os.path.join(directory, "kanban")
        if os.path.isdir(kdir) and kdir not in seen:
            seen.add(kdir)
            out.append((pid, kdir))
    local = os.path.join(ROOT, "kanban")
    if os.path.isdir(local) and local not in seen:
        out.insert(0, ("local", local))
    return out


def prune_one(kdir):
    days = load_board_settings(kdir)["syncedRetentionDays"]
    if days <= 0:
        return []
    cutoff = time.time() - days * 86400
    specs_text = ""
    try:
        specs_path = os.path.join(os.path.dirname(os.path.abspath(kdir)), "specs.md")
        if os.path.exists(specs_path):
            with open(specs_path) as f:
                specs_text = f.read()
    except OSError:
        pass
    removed = []
    for p in glob.glob(os.path.join(kdir, "*.md")):
        m = re.match(r"([A-Za-z][A-Za-z0-9]*-\d+)", os.path.basename(p))
        if not m:
            continue
        tid = m.group(1)
        try:
            with open(p) as f:
                text = f.read()
        except OSError:
            continue
        sm = re.search(r"(?m)^-\s*State:[ \t]*(.*)$", text)
        am = re.search(r"(?m)^-\s*Archived:[ \t]*(.*)$", text)
        if (sm.group(1).strip() if sm else "") != "Done":
            continue
        if (am.group(1).strip().lower() if am else "") not in ("yes", "true", "1"):
            continue
        if tid not in specs_text and ("(%s)" % tid) not in specs_text:
            continue
        dm = re.search(r"(?m)^-\s*Done at:[ \t]*(.*)$", text)
        um = re.search(r"(?m)^-\s*Updated at:[ \t]*(.*)$", text)
        ts = None
        for raw in ((dm.group(1).strip() if dm else ""),
                    (um.group(1).strip() if um else "")):
            if not raw:
                continue
            try:
                dt = datetime.fromisoformat(raw)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                ts = dt.timestamp()
                break
            except ValueError:
                continue
        if ts is None:
            try:
                ts = os.stat(p).st_mtime
            except OSError:
                continue
        if ts < cutoff:
            tm = re.search(r"^#\s*[A-Za-z][A-Za-z0-9]*-\d+\s*-\s*(.+)$", text, re.M)
            gm = re.search(r"(?m)^-\s*Goal:[ \t]*(.*)$", text)
            meta = {"id": tid,
                    "title": tm.group(1).strip() if tm else tid,
                    "goal": gm.group(1).strip() if gm else "",
                    "synced": True,
                    "deletedAt": datetime.now(timezone.utc).isoformat()}
            try:
                os.remove(p)
                removed.append(meta)
            except OSError:
                pass
    if removed:
        record_deleted_archived(kdir, removed)
        try:
            resync_board(kdir)
        except RuntimeError as ex:
            print("resync failed for %s: %s" % (kdir, ex))
    return removed


def main():
    try:
        with open(os.path.join(ROOT, "kanban", ".prune-heartbeat"), "w") as f:
            f.write(datetime.now(timezone.utc).isoformat())
    except OSError:
        pass
    total = []
    for pid, kdir in project_boards():
        for meta in prune_one(kdir):
            total.append({"project": pid, "task": meta["id"]})
    print(json.dumps({"pruned": total}))


if __name__ == "__main__":
    main()
