#!/usr/bin/env python3
"""Regenerate kanban/board.json (+ kanban/agents.json) from task markdown cards.

Usage: python3 scripts/sync-board.py
Reads kanban/*.md (except DONE.md), parses the header fields, writes JSON.
Agent status defaults to idle; edit kanban/agents.json or board.json to reflect
live agent activity, or have agents update it themselves.
"""
import json, re, glob, os, sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANBAN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "kanban")
OUT = os.path.join(KANBAN, "board.json")
COLUMNS = ["Backlog","Planned","Challenged","In Progress","Review","Done"]
MAX_ROUNDS = 12

def parse(path):
    with open(path) as f:
        text = f.read()
    # id from filename
    base = os.path.basename(path)
    m = re.match(r"([A-Za-z][A-Za-z0-9]*-\d+)", base)
    tid = m.group(1) if m else base.replace(".md","")
    # title from first heading
    hm = re.search(r"^#\s+(.+)$", text, re.M)
    title = hm.group(1).strip() if hm else tid
    # strip "T-001 — " / "BUG-001 - " prefix
    title = re.sub(r"^[A-Za-z][A-Za-z0-9]*-\d+\s*[—-]\s*", "", title)
    def field(name):
        # NOTE: [ \t]* after the colon on purpose: \s* would cross the
        # newline and slurp the next "- Key:" line into empty values.
        # The (?:...) group accepts the planner's "- Plan (revised ...):" headers.
        mm = re.search(r"^-\s*" + re.escape(name) + r"(?:\s*\(.*\))?:[ \t]*(.*)$", text, re.M)
        return mm.group(1).strip() if mm else ""
    def filled(name):
        v = field(name)
        if v.startswith("(filled by"):
            v = ""
        # append indented continuation lines (multiline Plan / notes)
        # (header match tolerates "- Plan (revised ...):" like field() does)
        pat = r"^-\s*" + re.escape(name) + r"(?:\s*\(.*\))?:"
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if re.match(pat, line):
                extra = []
                for nxt in lines[i+1:]:
                    if re.match(r"^-\s*\w.*:", nxt) and not nxt.startswith(" ") and not nxt.startswith("\t"):
                        break
                    if nxt.startswith(" ") or nxt.startswith("\t"):
                        extra.append(nxt.strip())
                    else:
                        break
                if extra:
                    v = (v + "\n" + "\n".join(extra)).strip()
                break
        return v
    state = field("State") or "Backlog"
    ttype = field("Type") or ""
    goal = field("Goal")
    owner = field("Owner chain")
    trigger = field("Trigger") or None
    hold = field("Hold") or None
    model = field("Model") or None
    archived = field("Archived").strip().lower() in ("yes", "true", "1")
    raw_bb = field("Blocked by")
    blocked_by = [p.strip() for p in raw_bb.split(",") if p.strip()] if raw_bb else []
    raw_err = field("Agent error")
    agent_error = None
    if raw_err:
        try:
            obj = json.loads(raw_err)
            agent_error = obj if isinstance(obj, dict) else None
        except Exception:
            agent_error = None
    steers = []
    for line in text.splitlines():
        mm = re.match(r"^-\s*Steer:\s*(.*)$", line)
        if mm:
            steers.append(mm.group(1).strip())
    steer = steers[-1] if steers else None
    steer_history = steers if steers else []
    timeline_raw = field("Timeline")
    try:
        timeline = json.loads(timeline_raw) if timeline_raw else []
        if not isinstance(timeline, list):
            timeline = []
    except Exception:
        timeline = []
    def ts(name):
        v = field(name)
        return v if v else None
    def num(name):
        try:
            return int(field(name) or 0)
        except ValueError:
            return 0
    # acceptance criteria checkboxes
    ac = []
    in_ac = False
    for line in text.splitlines():
        if re.match(r"^-\s*Acceptance criteria:", line):
            in_ac = True; continue
        if in_ac:
            mm = re.match(r"\s*-\s*\[([ xX])\]\s*(.+)$", line)
            if mm: ac.append({"text": mm.group(2).strip(), "done": mm.group(1).lower() == "x"})
            elif line.strip() and not line.startswith(" "): in_ac = False
    # planner questions ([Qn] ...) and user answers ([Qn] ...)
    questions, answers, in_q, in_a = [], {}, False, False
    for line in text.splitlines():
        if re.match(r"^-\s*Questions:", line):
            in_q, in_a = True, False; continue
        if re.match(r"^-\s*Answers:", line):
            in_q, in_a = False, True; continue
        if in_q:
            mm = re.match(r"\s*-\s*\[Q(\d+)\]\s*(.+?)\s*(?:\|\s*Type:\s*(radio|checkbox|text))?(?:\s*\|\s*Options:\s*(.+))?$", line)
            if mm:
                qid, qtext, qtype, opts = mm.group(1), mm.group(2).strip(), (mm.group(3) or "radio"), mm.group(4)
                # A real question ends with "?" (or offers options); anything
                # else under "- Questions:" is a note and must not render as one.
                if qtext.endswith("?") or opts or mm.group(3):
                    questions.append({"id": "Q" + qid, "text": qtext,
                                      "type": qtype,
                                      "options": [o.strip() for o in opts.split("/")] if opts else []})
            elif line.strip() and not line.startswith(" "): in_q = False
        elif in_a:
            mm = re.match(r"\s*-\s*\[Q(\d+)\]\s*(.+)$", line)
            if mm: answers["Q" + mm.group(1)] = mm.group(2).strip()
            elif line.strip() and not line.startswith(" "): in_a = False
    for q in questions:
        q["answered"] = q["id"] in answers
        if q["answered"]: q["answer"] = answers[q["id"]]
        if "type" not in q: q["type"] = "radio"
    pending = any(not q["answered"] for q in questions)
    return {"id": tid, "title": title, "state": state, "type": ttype, "goal": goal,
            "ownerChain": owner, "agent": None, "ac": ac,
            "blockedBy": blocked_by,
            "trigger": trigger,
            "hold": hold,
            "model": model,
            "archived": archived,
            "synced": False,
            "updatedAt": ts("Updated at") or None,
            "pickedUpAt": ts("Picked up at"),
            "firstChallengedAt": ts("First challenged at"),
            "doneAt": ts("Done at"),
            "pickedUpBy": ts("Picked up by") or None,
            "firstChallengedBy": ts("First challenged by") or None,
            "questions": questions,
            "pending": pending,
            "waitingSince": None,  # stamped below from previous board state
            "steer": steer,
            "steerHistory": steer_history,
            "timeline": timeline,
            "verdict": filled("Challenger verdict") or None,
            "review": filled("Review findings") or None,
            "plan": filled("Plan") or None,
            "implNotes": filled("Implementation notes") or None,
            "done": filled("Done") or None,
            "agentError": agent_error,
            "plannerRuns": num("Planner runs"),
            "challengerRuns": num("Challenger runs"),
            "autoRounds": num("Auto rounds"),
            "last": field("Last") or None,
            "updatedAt": None}

def _tid_num(p):
    m = re.match(r"[A-Za-z][A-Za-z0-9]*-(\d+)", os.path.basename(p))
    return int(m.group(1)) if m else 0


def _is_card(p):
    return bool(re.match(r"[A-Za-z][A-Za-z0-9]*-\d+", os.path.basename(p)))


def main():
    tasks = []
    for p in sorted((p for p in glob.glob(os.path.join(KANBAN, "*.md")) if _is_card(p)), key=_tid_num):
        tasks.append(parse(p))

    # synced = ticket has a section in the project's specs.md (written by POST /sync).
    specs_text = ""
    try:
        specs_path = os.path.join(os.path.dirname(os.path.abspath(KANBAN)), "specs.md")
        if os.path.exists(specs_path):
            with open(specs_path) as f:
                specs_text = f.read()
    except Exception:
        specs_text = ""
    if specs_text:
        for t in tasks:
            if (re.search(r"(?m)^## " + re.escape(t["id"]) + r" - ", specs_text)
                    or re.search(r"\(" + re.escape(t["id"]) + r"\)", specs_text)):
                t["synced"] = True

    # preserve agent status from existing board.json if present
    agents = [
        {"id":"kanban-planner","name":"Planner","status":"idle","task":None,"lastAction":""},
        {"id":"kanban-challenger","name":"Plan Challenger","status":"idle","task":None,"lastAction":""},
        {"id":"kanban-editor","name":"Editor (Coder)","status":"idle","task":None,"lastAction":""},
        {"id":"kanban-reviewer","name":"Reviewer","status":"idle","task":None,"lastAction":""},
    ]
    oldtasks = {}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT))
            oldmap = {a["id"]: a for a in old.get("agents", [])}
            for a in agents:
                if a["id"] in oldmap:
                    a.update(oldmap[a["id"]])
            oldtasks = {t["id"]: t for t in old.get("tasks", [])}
        except Exception:
            pass
    now_iso = datetime.now(timezone.utc).isoformat()
    for t in tasks:
        old = oldtasks.get(t["id"], {})
        if t["pending"]:
            t["waitingSince"] = old.get("waitingSince") or now_iso
        else:
            t["waitingSince"] = None
        # No backfill: cards without "- Updated at:" keep the last synced value.
        if not t["updatedAt"]:
            t["updatedAt"] = old.get("updatedAt") or now_iso

    task_ids = {t["id"] for t in tasks}
    for a in agents:
        if a.get("task") not in task_ids:
            a["status"] = "idle"; a["task"] = None
    board = {"updated": datetime.now(timezone.utc).isoformat(),
             "columns": COLUMNS, "maxAutoRounds": MAX_ROUNDS,
             "tasks": tasks, "agents": agents}
    with open(OUT, "w") as f:
        json.dump(board, f, indent=2)
    print("wrote", OUT, "with", len(tasks), "tasks")


if __name__ == "__main__":
    main()
