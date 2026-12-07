#!/usr/bin/env python3
"""Decide the next kanban actions (free check, no agent run).

Priority 0: cap cleanup at 12/12 auto rounds;
  finished work resting in In Progress advances to Review, staying queued
  for the reviewer.
Priority 1: queued - Trigger: flags only, FIFO by Queued at.
No auto-requests: agents run only queued tasks tagged for them. Stuck-at-cap tasks need a human.

Prints one JSON line: a list of action dicts (possibly empty).
At most one action per agent and one per task, so the runner can
dispatch the batch in parallel.
"""
MAX_AUTO_ROUNDS = 12
QUESTION_GRACE_SECONDS = 30
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANBAN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "kanban")


def read_card(path):
    with open(path) as f:
        text = f.read()

    def field(name):
        m = re.search(r"^-\s*" + re.escape(name) + r":[ \t]*(.*)$", text, re.M)
        return m.group(1).strip() if m else ""

    def num(name):
        try:
            return int(field(name) or 0)
        except ValueError:
            return 0

    base = os.path.basename(path)
    m = re.match(r"([A-Za-z][A-Za-z0-9]*-\d+)", base)
    verdict = field("Challenger verdict")
    review = field("Review findings")
    asked, answered, in_q, in_a = set(), set(), False, False
    for line in text.splitlines():
        if re.match(r"^-\s*Questions:", line):
            in_q, in_a = True, False; continue
        if re.match(r"^-\s*Answers:", line):
            in_q, in_a = False, True; continue
        if in_q:
            m2 = re.match(r"\s*-\s*\[(Q\d+)\]\s*(.+)$", line)
            # Only real questions ("?" or explicit options/type) count as asked;
            # notes in the Questions section must not pause the card.
            if m2 and (m2.group(2).rstrip().endswith("?")
                       or "| Options:" in m2.group(2) or "| Type:" in m2.group(2)):
                asked.add(m2.group(1))
            elif line.strip() and not line.startswith(" "): in_q = False
        elif in_a:
            m2 = re.match(r"\s*-\s*\[(Q\d+)\]", line)
            if m2: answered.add(m2.group(1))
            elif line.strip() and not line.startswith(" "): in_a = False
    pending = bool(asked - answered)
    last = field("Last")
    if not last:  # backfill pre-bookkeeping cards
        if verdict and verdict.split()[0].lower() in ("revise", "block"):
            last = "challenger"
        elif review and review.split()[0].lower() == "send-back":
            last = "reviewer"
    qraw = field("Queued at")
    try:
        qts = datetime.fromisoformat(qraw).timestamp() if qraw else None
    except ValueError:
        qts = None
    if qts is not None and str(qts) == "nan":
        qts = None
    raw_bb = field("Blocked by")
    blocked_by = [p.strip() for p in raw_bb.split(",") if p.strip()] if raw_bb else []
    return {"id": m.group(1) if m else base, "file": base,
            "state": field("State") or "Backlog",
            "trigger": field("Trigger") or None,
            "queued_at": qraw or "",
            "queued_ts": qts,
            "pending": pending,
            "hold": field("Hold") or None,
            "verdict": verdict, "last": last,
            "plannerRuns": num("Planner runs"),
            "challengerRuns": num("Challenger runs"),
            "autoRounds": num("Auto rounds"),
            "blockedBy": blocked_by,
            "title": (re.search(r"^#\s+(.+)$", text, re.M) or [None, ""])[1]}


def _task_file(kanban_dir, bid):
    matches = glob.glob(os.path.join(kanban_dir, "%s-*.md" % bid))
    if matches:
        return matches[0]
    m = re.fullmatch(r"([A-Za-z][A-Za-z0-9]*)-(\d+)", bid)
    if not m:
        return None
    prefix, n = m.group(1).upper(), int(m.group(2))
    for p in glob.glob(os.path.join(kanban_dir, "*-*.md")):
        mm = re.match(r"([A-Za-z][A-Za-z0-9]*)-(\d+)-", os.path.basename(p))
        if mm and mm.group(1).upper() == prefix and int(mm.group(2)) == n:
            return p
    return None


def blockers_satisfied(kanban_dir, ids):
    for bid in ids:
        path = _task_file(kanban_dir, bid)
        if not path:
            return False
        try:
            with open(path) as f:
                text = f.read()
        except OSError:
            return False
        m = re.search(r"(?m)^-\s*State:[ \t]*(.*)$", text)
        state = m.group(1).strip() if m else ""
        if state != "Done":
            return False
    return True


def set_trigger_line(path, agent):
    with open(path) as f:
        text = f.read()
    line = "- Trigger: %s" % agent if agent else "- Trigger:"
    if re.search(r"(?m)^-\s*Trigger:", text):
        text = re.sub(r"(?m)^-\s*Trigger:.*$", line, text)
    elif re.search(r"(?m)^-\s*State:", text):
        text = re.sub(r"(?m)^(-\s*State:.*)$", r"\1" + "\n" + line, text, count=1)
    else:
        text = line + "\n" + text
    if agent:
        qline = "- Queued at: %s" % datetime.now(timezone.utc).isoformat()
        if re.search(r"(?m)^-\s*Queued at:", text):
            text = re.sub(r"(?m)^-\s*Queued at:.*$", qline, text)
        else:
            text = re.sub(r"(?m)^(-\s*Trigger:.*)$", r"\1" + "\n" + qline, text, count=1)
    with open(path, "w") as f:
        f.write(text)


def main():
    cards = []
    for p in sorted(p for p in glob.glob(os.path.join(KANBAN, "*.md"))
                    if re.match(r"[A-Za-z][A-Za-z0-9]*-\d+", os.path.basename(p))):
        try:
            # Repair: a Review card with no trigger is not queued; re-queue reviewer.
            with open(p) as _f:
                _txt = _f.read()
            _sm = re.search(r"(?m)^-\s*State:[ \t]*(.*)$", _txt)
            _tm = re.search(r"(?m)^-\s*Trigger:[ \t]*(.*)$", _txt)
            if _sm and _sm.group(1).strip() == "Review" and (not _tm or not _tm.group(1).strip()):
                set_trigger_line(p, "kanban-reviewer")
            cards.append(read_card(p))
        except OSError:
            pass
    wsmap = {}
    try:
        with open(os.path.join(KANBAN, "board.json")) as f:
            wsmap = {t["id"]: t.get("waitingSince") for t in json.load(f).get("tasks", [])}
    except (OSError, ValueError):
        pass
    now = datetime.now(timezone.utc)
    for c in cards:
        ws = wsmap.get(c["id"])
        try:
            asked = datetime.fromisoformat(ws) if ws else None
        except ValueError:
            asked = None
        if asked is not None and asked.tzinfo is None:
            asked = asked.replace(tzinfo=timezone.utc)
        c["waitAge"] = (now - asked).total_seconds() if asked else None
        c["timedOut"] = bool(c["pending"]) and c["waitAge"] is not None and c["waitAge"] >= QUESTION_GRACE_SECONDS
    live = [c for c in cards if c["autoRounds"] < MAX_AUTO_ROUNDS]
    agents = ("kanban-planner", "kanban-challenger", "kanban-editor", "kanban-reviewer")
    batch, used_agents, used_tasks = [], set(), set()

    def emit(action):
        # one task per agent per tick, one agent per task per tick
        ag = action.get("agent")
        if ag and ag in used_agents:
            return
        if action["task"] in used_tasks:
            return
        if ag:
            used_agents.add(ag)
        used_tasks.add(action["task"])
        batch.append(action)

    for c in cards:  # cap cleanup: auto rounds hit 12/12 with stale trigger
        if c["autoRounds"] >= MAX_AUTO_ROUNDS and c["trigger"] in agents:
            emit({"action": "cap_clear", "agent": None,
                  "task": c["id"], "file": c["file"]})
    INF = float("inf")
    def sort_key(c):
        # timed-out question cards deprioritized so agent can take other tasks first
        skip = 1 if (c["pending"] and c["timedOut"]) else 0
        ts = c["queued_ts"] if c["queued_ts"] is not None else INF
        return (skip, ts, c["id"])
    ordered = sorted([c for c in live if c["trigger"] in agents], key=sort_key)
    for c in ordered:  # priority 1: queued triggers only, FIFO, skip held/capped
        if c["hold"] == c["trigger"]:
            continue
        if c["pending"] and not c["timedOut"]:
            continue  # fresh questions: agent skips for now, stays queued
        if c.get("blockedBy") and not blockers_satisfied(KANBAN, c["blockedBy"]):
            continue  # blocked: leave queued until all blockers Done
        emit({"action": "run", "agent": c["trigger"],
              "task": c["id"], "file": c["file"]})
    if not batch:
        print(json.dumps([{"action": "idle", "reason": "nothing actionable"}]))
    else:
        print(json.dumps(batch))


if __name__ == "__main__":
    sys.exit(main())
