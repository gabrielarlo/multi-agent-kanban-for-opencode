#!/usr/bin/env python3
"""Run one autonomous kanban step: sweep, run headless agents in parallel,
apply reviewer/challenger verdicts (they are read-only), resync the board.

Bounds: at most one task per agent per project per tick; explicit triggers
win. Per-project + per-agent locks mean a long editor run no longer blocks
the other agents on the next tick; a stale lock (>45min) is reaped.
File writes stay serial: pickup before the parallel runs, verdicts after.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANBAN = os.path.join(ROOT, "kanban")
PROJECTS_ROOT = os.environ.get("PROJECTS_ROOT", "/projects")
HOST_PREFIX = "/Volumes/PANDORA/PROJECTS"
DONE = None  # legacy: per-project DONE.md lives beside its cards (see apply_reviewer_verdict)
STALE_LOCK_SECONDS = 2700
OPENCODE = "/opt/homebrew/bin/opencode"
TIMEOUT = 600


def lock_name(project, agent):
    return "/tmp/kanban-sweep-%s-%s.lock" % (project, agent)


def acquire_agent_lock(project, agent):
    """True when this invocation owns the agent's lock for this project."""
    path = lock_name(project, agent)
    try:
        os.mkdir(path)
        return True
    except FileExistsError:
        try:
            if time.time() - os.stat(path).st_mtime > STALE_LOCK_SECONDS:
                os.rmdir(path)
                os.mkdir(path)
                return True
        except OSError:
            pass
        return False


def release_agent_lock(project, agent):
    try:
        os.rmdir(lock_name(project, agent))
    except OSError:
        pass


TASK_LOCK_TMPL = "/tmp/kanban-task-%s-%s.lock"


def task_live(project, task):
    """True when another sweep run is actively working this task."""
    try:
        return time.time() - os.stat(TASK_LOCK_TMPL % (project, task)).st_mtime < STALE_LOCK_SECONDS
    except OSError:
        return False


def acquire_task_lock(project, task):
    """Claim the task for this run; False means another run holds it."""
    path = TASK_LOCK_TMPL % (project, task)
    try:
        os.mkdir(path)
        return True
    except FileExistsError:
        try:
            if time.time() - os.stat(path).st_mtime > STALE_LOCK_SECONDS:
                os.rmdir(path)
                os.mkdir(path)
                return True
        except OSError:
            pass
        return False


def release_task_lock(project, task):
    try:
        os.rmdir(TASK_LOCK_TMPL % (project, task))
    except OSError:
        pass


# Serializes shared-file writes between worker threads: board.json
# (mark_agent + sync-board) and the DONE.md append. Task cards are
# per-task files, safe without the lock.
_BOARD_LOCK = threading.Lock()


def sh(args, **kw):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=TIMEOUT, **kw)


def touch_updated(path, _depth=0):
    # Stamp "- Updated at:" on every card mutation so the value persists
    # in the card file (sync-board only reads it). Guarded: no backfill,
    # no recursion.
    if _depth:
        return
    with open(path) as f:
        text = f.read()
    line = "- Updated at: %s" % datetime.now(timezone.utc).isoformat()
    if re.search(r"(?m)^-\s*Updated at:", text):
        text = re.sub(r"(?m)^-\s*Updated at:.*$", line, text)
    else:
        text = text.rstrip("\n") + "\n" + line + "\n"
    with open(path, "w") as f:
        f.write(text)


def set_state(path, state):
    with open(path) as f:
        text = f.read()
    text, n = re.subn(r"(?m)^(-\s*State:).*$", r"\1 " + state, text, count=1)
    with open(path, "w") as f:
        f.write(text)
    if n == 1:
        touch_updated(path)
    return n == 1


def task_state(path):
    with open(path) as f:
        for line in f:
            m = re.match(r"^-\s*State:[ \t]*(.*)$", line)
            if m:
                return m.group(1).strip()
    return "Backlog"


def card_state(path):
    """Fresh (state, verdict-word, last) snapshot for mode decisions."""
    with open(path) as f:
        text = f.read()
    def field(name):
        m = re.search(r"(?m)^-\s*" + re.escape(name) + r":[ \t]*(.*)$", text)
        return m.group(1).strip() if m else ""
    v = (field("Challenger verdict").split() or [""])[0].lower()
    return field("State") or "Backlog", v, field("Last")


def has_approve(path):
    with open(path) as f:
        text = f.read()
    m = re.search(r"(?m)^-\s*Challenger verdict:[ \t]*(.*)$", text)
    return bool(m) and "approve" in m.group(1).lower()


QUESTION_GRACE_SECONDS = 30


def question_timed_out(kanban_dir, tid):
    """True when the card still waits on user answers past the grace period.
    Reads board.json (single source of truth for waitingSince)."""
    try:
        with open(os.path.join(kanban_dir, "board.json")) as f:
            tasks = json.load(f).get("tasks", [])
    except (OSError, ValueError):
        return False
    for t in tasks:
        if t.get("id") != tid:
            continue
        if not t.get("pending"):
            return False
        try:
            asked = datetime.fromisoformat(t["waitingSince"])
        except (KeyError, TypeError, ValueError):
            return False
        if asked.tzinfo is None:
            asked = asked.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - asked).total_seconds() >= QUESTION_GRACE_SECONDS
    return False


def field_value(path, name):
    with open(path) as f:
        for line in f:
            m = re.match(r"^-\s*" + re.escape(name) + r":[ \t]*(.*)$", line)
            if m:
                return m.group(1).strip()
    return ""


def set_field(path, name, value):
    with open(path) as f:
        text = f.read()
    line = "- %s: %s" % (name, value)
    if re.search(r"(?m)^-\s*" + re.escape(name) + r":", text):
        text = re.sub(r"(?m)^-\s*" + re.escape(name) + r":.*$", line, text)
    else:
        text = line + "\n" + text
    with open(path, "w") as f:
        f.write(text)
    if name != "Updated at":
        touch_updated(path)


def _agent_error_message(stderr, stdout):
    msg = (stderr or "").strip() or (stdout or "").strip()
    msg = re.sub(r"\s+", " ", msg).strip()
    return msg[:4096]


def detect_rate_limit(text):
    s = (text or "").lower()
    return bool(re.search(r"\b429\b|rate.?limit|too many requests|retry[- ]after|try again in", s))


def retry_at_from_text(text, now):
    s = (text or "").lower()
    if not detect_rate_limit(s):
        return False, None
    m = re.search(r"retry[- ]after[: =]+(\d+)\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)?", s)
    if not m:
        m = re.search(r"try again in[: ]+(\d+)\s*(seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h)?", s)
    if m:
        n = int(m.group(1))
        unit = (m.group(2) or "s").lower()
        if unit.startswith("h"):
            delta = timedelta(hours=n)
        elif unit.startswith("m"):
            delta = timedelta(minutes=n)
        else:
            delta = timedelta(seconds=n)
        return True, (now + delta).isoformat()
    return True, (now + timedelta(seconds=60)).isoformat()


def set_agent_error(path, agent, kind, message, at, rate_limited, retry_at):
    payload = {
        "agent": agent,
        "kind": kind,
        "message": _agent_error_message(message, ""),
        "at": at,
        "rateLimited": bool(rate_limited),
        "retryAt": retry_at,
    }
    with open(path) as f:
        text = f.read()
    line = "- Agent error: " + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if re.search(r"(?m)^-\s*Agent error:", text):
        text = re.sub(r"(?m)^-\s*Agent error:.*$", line, text)
    elif re.search(r"(?m)^-\s*Plan:", text):
        text = re.sub(r"(?m)^(-\s*Plan:)", line + "\n" + r"\1", text, count=1)
    elif re.search(r"(?m)^-\s*Hold:", text):
        text = re.sub(r"(?m)^(-\s*Hold:.*)$", r"\1" + "\n" + line, text, count=1)
    else:
        text = text.rstrip("\n") + "\n" + line + "\n"
    with open(path, "w") as f:
        f.write(text)
    touch_updated(path)


def clear_agent_error(path):
    with open(path) as f:
        text = f.read()
    new, n = re.subn(r"(?m)^-\s*Agent error:.*$\n?", "", text)
    if n:
        with open(path, "w") as f:
            f.write(new)
        touch_updated(path)


# Pickup moves the card into the agent's working column (real Kanban WIP).
# Completion verdicts move it onward (or back).
# In Progress owns no manual trigger: it advances to Review on its own,
# staying queued for the reviewer (editor -> Review/reviewer).
EXPECTED = {
    "Backlog": ("kanban-planner",),
    "Planned": ("kanban-planner", "kanban-challenger"),
    "Challenged": ("kanban-editor",),
    "In Progress": ("kanban-editor",),
    "Review": ("kanban-reviewer",),
}
WORKING_STATE = {
    "kanban-planner": ("Backlog", "Planned"),
    "kanban-challenger": ("Planned", "Challenged"),
    "kanban-editor": ("Challenged", "In Progress"),
    "kanban-reviewer": ("Review", "Review"),
}


def bump(path, name):
    with open(path) as f:
        text = f.read()
    m = re.search(r"(?m)^-\s*" + re.escape(name) + r":[ \t]*(\d+)", text)
    n = int(m.group(1)) + 1 if m else 1
    line = "- %s: %d" % (name, n)
    if m:
        text = re.sub(r"(?m)^-\s*" + re.escape(name) + r":.*$", line, text)
    else:
        text = line + "\n" + text
    with open(path, "w") as f:
        f.write(text)
    touch_updated(path)
    return n


def revert_pickup(path, agent, task):
    if agent in WORKING_STATE:
        src, dst = WORKING_STATE[agent]
        if (src != dst and agent not in EXPECTED.get(dst, ())
                and task_state(path) == dst):
            set_state(path, src)
            print("%s pickup reverted to %s for retry" % (task, src))


def set_trigger_line(path, agent, stamp=True):
    with open(path) as f:
        text = f.read()
    line = "- Trigger: %s" % agent if agent else "- Trigger:"
    if re.search(r"(?m)^-\s*Trigger:", text):
        text = re.sub(r"(?m)^-\s*Trigger:.*$", line, text)
    elif re.search(r"(?m)^-\s*State:", text):
        text = re.sub(r"(?m)^(-\s*State:.*)$", r"\1" + "\n" + line, text, count=1)
    else:
        text = line + "\n" + text
    if agent and stamp:
        qline = "- Queued at: %s" % datetime.now(timezone.utc).isoformat()
        if re.search(r"(?m)^-\s*Queued at:", text):
            text = re.sub(r"(?m)^-\s*Queued at:.*$", qline, text)
        else:
            text = re.sub(r"(?m)^(-\s*Trigger:.*)$", r"\1" + "\n" + qline, text, count=1)
    elif not agent:
        text = re.sub(r"(?m)^-\s*Queued at:.*$\n?", "", text)
    with open(path, "w") as f:
        f.write(text)
    touch_updated(path)


def retag(path, agent):
    set_trigger_line(path, agent, stamp=True)


def clear_queue(path):
    set_trigger_line(path, "", stamp=True)


def mark_agent(kanban_dir, agent, status, task, action):
    """Show live agent activity on the board (sync-board preserves agents)."""
    path = os.path.join(kanban_dir, "board.json")
    try:
        with open(path) as f:
            board = json.load(f)
    except (OSError, ValueError):
        return
    for a in board.get("agents", []):
        if a.get("id") == agent:
            a["status"] = status
            a["task"] = task
            a["lastAction"] = action
    with open(path, "w") as f:
        json.dump(board, f, indent=2)


def one_line_tail(output, limit=300):
    return re.sub(r"\s+", " ", output.strip()[-limit:]).strip()


NONE_RE = re.compile(r"^(none|n/a|na|-|no questions?( needed| required)?|nothing|nope)\.?$", re.IGNORECASE)


def extract_user_questions(output):
    """Pull question lines from a 'Questions to ask user:' section.
    Returns [] when the section is missing or explicitly empty."""
    lines = output.splitlines()
    start, first = None, ""
    for i, l in enumerate(lines):
        m = re.match(r"^\s*\*{0,2}\s*questions to ask user\s*:?\*{0,2}\s*(.*)$", l, re.IGNORECASE)
        if m:
            start, first = i, m.group(1).strip()
            break
    if start is None:
        return []
    qs = []
    if first:
        qs.append(re.sub(r"^[-*]\s*|\d+[.)]\s*", "", first).strip())
    for l in lines[start + 1:]:
        if re.match(r"^\s*\*{0,2}verdict\*{0,2}\s*:", l, re.IGNORECASE):
            break
        if re.match(r"^\s*\*\*.+\*\*\s*:?\s*$", l):
            break
        m = re.match(r"^\s*(?:[-*]|\d+[.)])\s*(.+)$", l)
        if m:
            qs.append(m.group(1).strip())
    return [q for q in qs if q and not NONE_RE.match(q)][:5]


def append_questions(path, questions):
    """Append `- [Qn] ...` entries, continuing existing numbering."""
    if not questions:
        return 0
    with open(path) as f:
        text = f.read()
    used = [int(n) for n in re.findall(r"(?m)^\s*-\s*\[Q(\d+)\]", text)]
    nxt = max(used, default=0) + 1
    lines = text.split("\n")
    try:
        qi = next(i for i, l in enumerate(lines) if re.match(r"^-\s*Questions:", l))
    except StopIteration:
        anchor = next((i for i, l in enumerate(lines) if re.match(r"^-\s*Plan:", l)), len(lines))
        lines[anchor:anchor] = ["- Questions:"]
        qi = anchor
    ins = qi + 1
    while ins < len(lines) and re.match(r"^\s*-\s*\[Q\d+\]", lines[ins]):
        ins += 1
    for q in questions:
        lines.insert(ins, "  - [Q%d] %s" % (nxt, q))
        ins += 1
        nxt += 1
    with open(path, "w") as f:
        f.write("\n".join(lines))
    touch_updated(path)
    return len(questions)


def apply_challenger_verdict(task, path, output):
    """Challenger cannot write (read-only): apply its verdict here."""
    verdicts = re.findall(r"(?m)^Verdict:\s*(approve|revise|block)\s*$", output)
    if not verdicts:
        print("no parseable verdict for %s; reverting for retry (keep queued)" % task)
        revert_pickup(path, "kanban-challenger", task)
        set_trigger_line(path, "kanban-challenger", stamp=False)
        return
    verdict = verdicts[-1]
    set_field(path, "Challenger verdict",
                "%s (auto-sweep): %s" % (verdict, one_line_tail(output)))
    nq = append_questions(path, extract_user_questions(output))
    if nq:
        print("%s: %d user question(s) added to the card" % (task, nq))
    bump(path, "Challenger runs")
    set_field(path, "Last", "challenger")
    if verdict == "approve":
        set_state(path, "Challenged")
        retag(path, "kanban-editor")
        print("%s approved -> Challenged, queued editor" % task)
    else:
        set_state(path, "Planned")
        retag(path, "kanban-planner")
        print("%s %s -> Planned, queued planner" % (task, verdict))


def apply_reviewer_verdict(task, path, output):
    """Reviewer cannot write (read-only): apply its verdict here."""
    verdicts = re.findall(r"(?m)^Verdict:\s*(approve|send-back)\s*$", output)
    if not verdicts:
        print("no parseable verdict for %s; reverting for retry (keep queued)" % task)
        revert_pickup(path, "kanban-reviewer", task)
        set_trigger_line(path, "kanban-reviewer", stamp=False)
        return
    verdict = verdicts[-1]
    if verdict == "approve":
        set_field(path, "Review findings", "approve (auto-sweep): " + one_line_tail(output))
        set_field(path, "Done at", datetime.now(timezone.utc).isoformat())
        set_state(path, "Done")
        clear_queue(path)
        set_field(path, "Done", "%s auto-approved by kanban-reviewer" % date.today().isoformat())
        with open(path) as f:
            title = (re.search("^#\\s+T-\\d+\\s*[-\\u2014]\\s*(.+)$", f.read(), re.M) or [None, task])[1]
        with _BOARD_LOCK:
            with open(os.path.join(os.path.dirname(path), "DONE.md"), "a") as f:
                f.write("- %s - %s - done %s - chain: auto - approved by reviewer (auto-sweep)\n"
                        % (task, title.strip(), date.today().isoformat()))
        print("%s approved -> Done" % task)
    else:
        set_state(path, "Planned")
        set_field(path, "Review findings",
                    "send-back (auto-sweep): " + one_line_tail(output))
        set_field(path, "Last", "reviewer")
        retag(path, "kanban-planner")
        print("%s sent back -> Planned, queued planner" % task)


def handle_single(decision):
    """Run one explicit-trigger action: pickup, blocking agent run, verdict.

    Runs in a worker thread; touches only its own task card. Shared files
    (board.json, DONE.md) go through _BOARD_LOCK. The task lock keeps two
    overlapping ticks from working the same card; the trigger line stays
    set on the busy path so the next tick retries.
    """
    agent, task, fname = (decision.get("agent"), decision.get("task"), decision.get("file"))
    kanban_dir = decision.get("kanban") or KANBAN
    project = decision.get("project") or "local"
    proj_root = os.path.dirname(os.path.abspath(kanban_dir))
    sync_cmd = [sys.executable, os.path.join(ROOT, "scripts", "sync-board.py"), kanban_dir]
    path = os.path.join(kanban_dir, fname or "")
    if not fname or not os.path.exists(path):
        print("card gone; skipping %s" % task)
        return
    if not acquire_task_lock(project, task):
        print("%s already running elsewhere; keeping trigger for retry" % task)
        return
    try:
        state = task_state(path)
        if state == "In Progress" and agent != "kanban-editor":
            print("%s finished work resting in In Progress -> Review, queued reviewer" % task)
            set_state(path, "Review")
            retag(path, "kanban-reviewer")
            with _BOARD_LOCK:
                sh(sync_cmd)
            return
        if agent not in EXPECTED.get(state, ()):
            print("%s does not own %s (%s); clearing stale trigger" % (agent, state, task))
            set_trigger_line(path, "")
            with _BOARD_LOCK:
                sh(sync_cmd)
            return
        if state == "Challenged" and not has_approve(path):
            print("%s needs revision, not editing; back to Planned, queued planner" % task)
            set_state(path, "Planned")
            retag(path, "kanban-planner")
            with _BOARD_LOCK:
                sh(sync_cmd)
            return
        print("dispatching %s on %s" % (agent, task))
        # Pickup transfers the card into the agent's working column so
        # progress is visible on the board while the agent works.
        if agent in WORKING_STATE:
            src, dst = WORKING_STATE[agent]
            if task_state(path) == src and src != dst:
                set_state(path, dst)
                print("%s picked up -> %s" % (task, dst))
        mode = decision.get("mode") or ""
        if agent in ("kanban-planner", "kanban-challenger"):
            state, v, last = card_state(path)
            if agent == "kanban-planner":
                if question_timed_out(kanban_dir, task):
                    mode = "timeout"
                elif last == "reviewer":
                    mode = "replan"
                elif v in ("revise", "block"):
                    mode = "revise"
            else:
                if last == "planner" and v in ("revise", "block"):
                    mode = "rechallenge"
        if agent == "kanban-editor" and task_state(path) == "In Progress":
            mode = "resume"
        rounds = bump(path, "Auto rounds")
        if rounds >= 12:
            clear_queue(path)
            set_field(path, "Hold", agent)
            set_field(path, "Last", "needs-human")
            print("%s hit 12/12 -> queue cleared, needs human" % task)
            with _BOARD_LOCK:
                mark_agent(kanban_dir, agent, "idle", None, "%s capped at 12/12" % task)
                sh(sync_cmd)
            return
        # timing: stamp pickup (first time) and first-challenge
        now_iso = datetime.now(timezone.utc).isoformat()
        if not field_value(path, "Picked up at"):
            set_field(path, "Picked up at", now_iso)
            set_field(path, "Picked up by", agent)
        if agent == "kanban-challenger" and not field_value(path, "First challenged at"):
            set_field(path, "First challenged at", now_iso)
            set_field(path, "First challenged by", agent)
        # Persist the current UI-selected model on pickup only; selection
        # changes alone never touch cards.
        try:
            with open(os.path.join(ROOT, "models.json")) as f:
                selected = str(json.load(f).get("selected", "")).strip()
            if selected:
                set_field(path, "Model", selected)
        except (OSError, ValueError):
            pass
        # queue tag stays while running; FIFO position preserved
        with _BOARD_LOCK:
            mark_agent(kanban_dir, agent, "working", task, "Picked up %s" % task)
            sh(sync_cmd)
        STEER = (" Consider any `- Steer:` lines on the card as binding user direction "
                 "(latest entry wins); incorporate them into your output and never ignore them.")
        if agent == "kanban-planner":
            if mode == "timeout":
                prompt = ("Task %s has unanswered user questions older than 30 seconds. Read kanban/%s, "
                          "proceed on best judgment: record each assumption as a decided fact in the plan, "
                          "incorporate any challenger verdict or review feedback present, do NOT re-ask the "
                          "open questions, keep state Planned. Do not implement." % (task, fname)) + STEER
            elif mode == "revise":
                prompt = ("Task %s was returned by the challenger. Read kanban/%s, "
                          "address EACH must-fix item from the challenger verdict in a revised plan, "
                          "keep state Planned. Do not implement." % (task, fname)) + STEER
            elif mode == "replan":
                prompt = ("Task %s was sent back by the reviewer. Read kanban/%s and the review findings, "
                          "replan to fix them, keep state Planned. Do not implement." % (task, fname)) + STEER
            else:
                prompt = ("Task %s is in Backlog with an explicit run request. Read kanban/%s, "
                          "write the plan + to-do into the card, move it to Planned. "
                          "Do not implement." % (task, fname)) + STEER
        elif agent == "kanban-challenger":
            prompt = ("Task %s is in Planned (revision round). Read kanban/%s, "
                      "challenge the revised plan against the previous must-fix items, and end your "
                      "ENTIRE response with exactly one line: "
                      "Verdict: approve  OR  Verdict: revise  OR  Verdict: block" % (task, fname)) + STEER
        elif agent == "kanban-reviewer":
            prompt = ("Task %s is in Review. Read kanban/%s, verify its ACs, "
                      "and end your ENTIRE response with exactly one line: "
                      "Verdict: approve  OR  Verdict: send-back" % (task, fname)) + STEER
        elif agent == "kanban-editor":
            if mode == "resume":
                prompt = ("Task %s is In Progress. Read kanban/%s, continue the work per plan, "
                          "and when done move it to Review with check evidence." % (task, fname)) + STEER
            elif has_approve(path):
                prompt = ("Task %s is Challenged with an approve verdict. Read kanban/%s, "
                          "implement the plan with the smallest change, move it to "
                          "Review with check evidence." % (task, fname)) + STEER
            else:
                prompt = ("Task %s is in Challenged with no recorded approval. Read kanban/%s, "
                          "use your judgment on the plan as written, implement the smallest change, "
                          "move it to Review with check evidence." % (task, fname)) + STEER
        else:
            print("unknown agent %s; skipping" % agent)
            return
        try:
            cmd = [OPENCODE, "run", "--agent", agent, "--archived"]
            # Actually run with the UI-selected model (recorded on the card at
            # pickup above); without --model the agent uses its own default.
            try:
                with open(os.path.join(ROOT, "models.json")) as f:
                    run_model = str(json.load(f).get("selected", "")).strip()
            except (OSError, ValueError):
                run_model = ""
            if run_model:
                cmd += ["--model", run_model]
            run = sh(cmd + ["--title", "kanban auto: %s on %s" % (agent, task), prompt],
                     cwd=proj_root)
        except subprocess.TimeoutExpired as e:
            now = datetime.now(timezone.utc)
            raw = (e.stderr or "") or (e.stdout or "")
            raw = (raw if isinstance(raw, str) else raw.decode("utf-8", "replace"))
            msg = ("timeout after %ss: %s" % (TIMEOUT, raw)).strip()
            limited, retry_at = retry_at_from_text(msg, now)
            set_agent_error(path, agent, "timeout", msg, now.isoformat(), limited, retry_at)
            print("%s on %s timed out; re-requesting" % (agent, task))
            revert_pickup(path, agent, task)
            set_trigger_line(path, agent, stamp=False)  # retry keeps FIFO position
            with _BOARD_LOCK:
                mark_agent(kanban_dir, agent, "idle", None, "%s timed out" % task)
                sh(sync_cmd)
            return
        print((run.stdout or "")[-2000:])
        if run.returncode != 0:
            now = datetime.now(timezone.utc)
            raw = (run.stderr or "").strip() or (run.stdout or "").strip()
            limited, retry_at = retry_at_from_text(raw, now)
            set_agent_error(path, agent, "exit %d" % run.returncode, raw, now.isoformat(), limited, retry_at)
            print("agent run failed (exit %d): %s" % (run.returncode, (run.stderr or "")[-500:]))
            revert_pickup(path, agent, task)
            set_trigger_line(path, agent, stamp=False)  # retry keeps FIFO position
            with _BOARD_LOCK:
                mark_agent(kanban_dir, agent, "idle", None, "%s run failed" % task)
                sh(sync_cmd)
            return
        clear_agent_error(path)
        set_field(path, "Hold", "")
        if agent == "kanban-planner":
            bump(path, "Planner runs")
            set_field(path, "Last", "planner")
            if task_state(path) == "Backlog":
                set_state(path, "Planned")
            retag(path, "kanban-challenger")
            if mode == "timeout":
                # timed-out questions stay queued on same agent; agent skips for now
                print("%s timeout: stays queued on %s" % (task, agent))
        elif agent == "kanban-reviewer":
            set_field(path, "Last", "reviewer")
            apply_reviewer_verdict(task, path, run.stdout or "")
        elif agent == "kanban-editor":
            set_field(path, "Last", "editor")
            retag(path, "kanban-reviewer")
        elif agent == "kanban-challenger":
            apply_challenger_verdict(task, path, run.stdout or "")
        with _BOARD_LOCK:
            mark_agent(kanban_dir, agent, "idle", None, "%s run finished" % task)
            sh(sync_cmd)
        print("%s done" % task)
    finally:
        release_task_lock(project, task)


def project_boards():
    """All managed boards: local ROOT/kanban plus every registered project
    with a readable kanban/ dir. Returns [(pid, kanban_dir)]."""
    out = []
    try:
        with open(os.path.join(ROOT, "projects.json")) as f:
            projects = json.load(f).get("projects", [])
    except (OSError, ValueError):
        projects = []
    seen_dirs = set()
    for p in projects:
        pid = p.get("id") or ""
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", pid):
            continue
        directory = p.get("directory") or ""
        if directory.startswith(HOST_PREFIX) and os.path.isdir(PROJECTS_ROOT):
            directory = os.path.join(
                PROJECTS_ROOT, directory[len(HOST_PREFIX):].lstrip("/"))
        kdir = os.path.join(directory, "kanban")
        if os.path.isdir(kdir) and kdir not in seen_dirs:
            seen_dirs.add(kdir)
            out.append((pid, kdir))
    local = os.path.join(ROOT, "kanban")
    if os.path.isdir(local) and local not in seen_dirs:
        out.insert(0, ("local", local))
    return out


def sync_dir(kanban_dir):
    sh([sys.executable, os.path.join(ROOT, "scripts", "sync-board.py"), kanban_dir])


def reap_stale_agents(projects):
    """Clear dead 'working' badges: status working while the agent's lock
    is free means the run died between pickup and finish (kill/reboot/sleep)
    and nothing else will ever clear it. A live run always holds its lock."""
    for pid, kdir in projects:
        board_path = os.path.join(kdir, "board.json")
        try:
            with open(board_path) as f:
                board = json.load(f)
        except (OSError, ValueError):
            continue
        changed = False
        for a in board.get("agents", []):
            if a.get("status") == "working" and acquire_agent_lock(pid, a.get("id")):
                try:
                    a["status"] = "idle"
                    a["task"] = None
                    a["lastAction"] = "reaped stale pickup"
                    changed = True
                finally:
                    release_agent_lock(pid, a.get("id"))
        if changed:
            try:
                with open(board_path, "w") as f:
                    json.dump(board, f, indent=2)
            except OSError:
                pass


def main():
    held = []
    try:
        # Heartbeat every tick (even idle): the board's pickup countdown
        # reads this instead of guessing the LaunchAgent cadence.
        try:
            with open(os.path.join(KANBAN, ".sweep-heartbeat"), "w") as f:
                f.write(datetime.now(timezone.utc).isoformat())
        except OSError:
            pass
        projects = project_boards()
        reap_stale_agents(projects)
        batch = []
        for pid, kdir in projects:
            r = sh([sys.executable, os.path.join(ROOT, "scripts", "kanban-sweep.py"), kdir])
            try:
                decisions = json.loads((r.stdout or "").strip().splitlines()[-1])
            except (ValueError, IndexError):
                print("sweep undecidable for %s; skipping" % pid)
                continue
            if isinstance(decisions, dict):
                decisions = [decisions]  # legacy single-decision output
            for d in decisions:
                if d.get("action") in ("run", "request", "advance", "cap_clear"):
                    d["project"] = pid
                    d["kanban"] = kdir
                    batch.append(d)
        # One task per agent per project per tick (task ids may repeat across projects).
        seen = set()
        deduped = []
        for d in batch:
            key = (d.get("project"), d.get("agent"), d.get("task"))
            if d.get("action") == "run":
                key = ("run",) + key
            if key in seen:
                continue
            seen.add(key)
            deduped.append(d)
        batch = deduped
        if not batch:
            print("idle: nothing actionable")
            return
        touched_dirs = set()
        runs = []
        for decision in batch:
            if decision.get("action") != "run":
                agent, task, fname = (decision.get("agent"), decision.get("task"), decision.get("file"))
                path = os.path.join(decision["kanban"], fname or "")
                if not fname or not os.path.exists(path):
                    print("card gone; skipping %s" % task)
                    continue
                if task_live(decision["project"], task):
                    print("%s busy; deferring %s" % (task, decision.get("action")))
                    continue
                if decision.get("action") == "cap_clear":
                    print("%s at 12/12 -> clearing queue, needs human" % task)
                    prior = field_value(path, "Trigger") or "capped"
                    clear_queue(path)
                    set_field(path, "Hold", prior)
                    set_field(path, "Last", "needs-human")
                elif decision.get("action") == "advance":
                    print("%s approved plan resting in Planned -> %s" % (task, decision.get("to")))
                    set_state(path, decision.get("to"))
                else:
                    print("requesting %s on %s (cancelable)" % (agent, task))
                    set_trigger_line(path, agent)
                touched_dirs.add(decision["kanban"])
            else:
                runs.append(decision)
        owned = []
        for decision in runs:
            if acquire_agent_lock(decision["project"], decision.get("agent")):
                owned.append(decision)
            else:
                print("%s busy; skipping %s this tick" % (decision.get("agent"), decision.get("task")))
        held = [(d["project"], d.get("agent")) for d in owned]
        for kdir in sorted(touched_dirs):
            sync_dir(kdir)
        if not owned:
            print("board resynced" if touched_dirs else "nothing to run")
            return
        with ThreadPoolExecutor(max_workers=len(owned)) as ex:
            list(ex.map(handle_single, owned))
        for kdir in sorted(touched_dirs | {d["kanban"] for d in owned}):
            sync_dir(kdir)
        print("board resynced")
    finally:
        for project, agent in held:
            release_agent_lock(project, agent)


if __name__ == "__main__":
    sys.exit(main())
