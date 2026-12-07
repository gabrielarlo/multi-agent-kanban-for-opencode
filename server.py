#!/usr/bin/env python3
"""Kanban monitor server: static files + JSON API for the manual project registry.

GET  /, /index.html, /board.html, /projects.json, ...  -> static files
POST /api/projects {"directory": ..., "name": ..., "description": ...}
  -> validates, appends to projects.json (1 directory = 1 project).
"""
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from tickets import TicketStore, check_archivable, check_deletable

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECTS_FILE = os.path.join(ROOT, "projects.json")
KANBAN_DIR = os.path.join(ROOT, "kanban")
SYNC_BOARD = os.path.join(ROOT, "scripts", "sync-board.py")
MODELS_FILE = os.path.join(ROOT, "models.json")
DEFAULT_MODELS = ["muse-spark", "laya", "decider"]

# Matches com.user.kanban-sweep plist StartInterval.
SWEEP_INTERVAL_SECONDS = 30
SWEEP_HEARTBEAT = os.path.join(KANBAN_DIR, ".sweep-heartbeat")

# Generic ticket id: letter-first prefix + digits. Legacy T- and configured
# prefixes both match, so old cards keep working with no migration.
TICKET_ID = r"[A-Za-z][A-Za-z0-9]*-\d+"
DEFAULT_TICKET_PREFIX = "T"
_TICKET_PREFIX_RE = re.compile(r"[A-Z][A-Z0-9]{0,15}")


def normalize_ticket_prefix(value):
    """Uppercase, validated prefix. Raises ValueError when invalid."""
    p = str(value).strip().upper()
    if not _TICKET_PREFIX_RE.fullmatch(p):
        raise ValueError(
            "ticketPrefix must be 1-16 chars, start with a letter, letters/digits only")
    return p


def sweep_status():
    """Real sweeper countdown: last tick from the heartbeat file the
    sweep writes every tick (even idle), next tick one interval later."""
    now = datetime.now(timezone.utc)
    try:
        with open(SWEEP_HEARTBEAT) as f:
            last = datetime.fromisoformat(f.read().strip())
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
    except (OSError, ValueError):
        return {"interval": SWEEP_INTERVAL_SECONDS, "lastRun": None, "nextIn": None}
    elapsed = (now - last).total_seconds()
    nxt = SWEEP_INTERVAL_SECONDS - (elapsed % SWEEP_INTERVAL_SECONDS) if elapsed >= 0 else SWEEP_INTERVAL_SECONDS
    return {"interval": SWEEP_INTERVAL_SECONDS,
            "lastRun": last.isoformat(), "nextIn": int(nxt)}


_MODEL_CACHE = {"at": 0.0, "items": []}
LEGACY_MODEL_MATCH = {"muse-spark": "opencode-go/muse-spark-1.3-contributor"}


def _same_day(a, b):
    la, lb = time.localtime(a), time.localtime(b)
    return (la.tm_year, la.tm_yday) == (lb.tm_year, lb.tm_yday)


def fetch_opencode_models():
    """Live list replicating the OpenCode model selector. Cached until midnight."""
    now = time.time()
    if _MODEL_CACHE["items"] and _same_day(_MODEL_CACHE["at"], now):
        return list(_MODEL_CACHE["items"])
    try:
        r = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=25)
        items = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
    except (OSError, subprocess.SubprocessError):
        items = []
    if items:
        _MODEL_CACHE.update(at=now, items=items)
        return list(items)
    return list(_MODEL_CACHE["items"])


def resolve_selected(selected, defaults):
    selected = (selected or "").strip()
    if selected in defaults:
        return selected
    if selected in LEGACY_MODEL_MATCH and LEGACY_MODEL_MATCH[selected] in defaults:
        return LEGACY_MODEL_MATCH[selected]
    short = selected.split("/")[-1]
    cands = [m for m in defaults if m.split("/")[-1] == short or m.split("/")[-1].startswith(short + "-")]
    if cands:
        return sorted(cands)[-1]
    return defaults[0] if defaults else ""


SWEEP_LOCK_STALE_SECONDS = 2700


def reap_dead_badges(pid, board_path, board):
    """Auto-repair on read: a 'working' badge whose sweep lock exists but is
    older than the stale threshold is a dead run (kill/reboot/sleep).
    A missing lock proves nothing: the sweep runs on the host while this
    server runs in a container with its own /tmp, so a lock-free working
    badge is the normal live case here. The host sweep (which can see its
    own locks) owns that reap; this side only clears provably stale locks.
    Returns True when the board was repaired."""
    repaired = False
    for a in board.get("agents", []):
        if a.get("status") != "working":
            continue
        try:
            age = time.time() - os.stat(
                "/tmp/kanban-sweep-%s-%s.lock" % (pid, a.get("id"))).st_mtime
            live = age < SWEEP_LOCK_STALE_SECONDS
        except OSError:
            continue  # lock invisible from here (container/host split): not ours to reap
        if not live:
            a["status"] = "idle"
            a["task"] = None
            a["lastAction"] = "reaped stale pickup"
            repaired = True
    if repaired:
        try:
            with open(board_path, "w") as f:
                json.dump(board, f, indent=2)
        except OSError:
            return False
    return repaired


def load_models():
    """Defaults replicate the OpenCode selector; file persists selection."""
    live = fetch_opencode_models()
    try:
        with open(MODELS_FILE) as f:
            data = json.load(f)
        stored_defaults = [str(m) for m in data.get("defaults", []) if str(m).strip()]
        stored_selected = str(data.get("selected", "")).strip()
    except (OSError, ValueError, AttributeError):
        stored_defaults, stored_selected = [], ""
    defaults = live or stored_defaults or list(DEFAULT_MODELS)
    selected = resolve_selected(stored_selected, defaults)
    return {"defaults": defaults, "selected": selected}

# State -> agent that owns the next gate. Done takes no trigger.
# In Progress advances to Review on its own, so it owns no trigger.
NEXT_AGENT = {
    "Backlog": "kanban-planner",
    "Planned": "kanban-challenger",
    "Challenged": "kanban-editor",
    "In Progress": "kanban-editor",
    "Review": "kanban-reviewer",
}


def resync_board(board_dir=None):
    """Rebuild board.json from the task cards. Convergent with the
    60s LaunchAgent loop: same inputs, same output."""
    cmd = [sys.executable, SYNC_BOARD]
    if board_dir and os.path.abspath(board_dir) != KANBAN_DIR:
        cmd.append(os.path.abspath(board_dir))
    try:
        subprocess.run(cmd, capture_output=True,
                       timeout=55, check=True)
    except (OSError, subprocess.SubprocessError) as ex:
        raise RuntimeError("board resync failed: %s" % ex)


BOARD_SEED_AGENTS = [
    {"id": "kanban-planner", "name": "Planner", "status": "idle", "task": None, "lastAction": ""},
    {"id": "kanban-challenger", "name": "Plan Challenger", "status": "idle", "task": None, "lastAction": ""},
    {"id": "kanban-editor", "name": "Editor (Coder)", "status": "idle", "task": None, "lastAction": ""},
    {"id": "kanban-reviewer", "name": "Reviewer", "status": "idle", "task": None, "lastAction": ""},
]
BOARD_COLUMNS = ["Backlog", "Planned", "Challenged", "In Progress", "Review", "Done"]


def ensure_board(board_dir):
    """Create kanban/ with a seeded board.json + DONE.md when missing.
    Lets any directory (even empty) become a managed board."""
    try:
        os.makedirs(board_dir, exist_ok=True)
    except OSError as ex:
        raise RuntimeError("cannot create board directory: %s" % ex)
    board_path = os.path.join(board_dir, "board.json")
    if not os.path.exists(board_path):
        board = {"updated": datetime.now(timezone.utc).isoformat(),
                 "columns": BOARD_COLUMNS, "maxAutoRounds": 12,
                 "tasks": [], "agents": [dict(a) for a in BOARD_SEED_AGENTS]}
        try:
            with open(board_path, "w") as f:
                json.dump(board, f, indent=2)
        except OSError as ex:
            raise RuntimeError("cannot seed board.json: %s" % ex)
    done_path = os.path.join(board_dir, "DONE.md")
    if not os.path.exists(done_path):
        try:
            with open(done_path, "w") as f:
                f.write("# Done (append-only)\n")
        except OSError as ex:
            raise RuntimeError("cannot seed DONE.md: %s" % ex)
    # Keep generated board state out of version control.
    try:
        root = os.path.dirname(os.path.abspath(board_dir))
        gi = os.path.join(root, ".gitignore")
        entry = os.path.basename(os.path.abspath(board_dir)) + "/"
        lines = []
        if os.path.exists(gi):
            with open(gi) as f:
                lines = f.read().splitlines()
        if entry not in [ln.strip() for ln in lines]:
            with open(gi, "a") as f:
                if lines and not lines[-1].strip() == "":
                    f.write("\n")
                f.write(entry + "\n")
    except OSError:
        pass
    return board_dir


def normalize_favorite_models(value):
    """Trim, drop non-strings and duplicates, keep order."""
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        if not isinstance(item, str):
            continue
        model = item.strip()
        if model and model not in out:
            out.append(model)
    return out


def load_board_settings(board_dir):
    try:
        with open(os.path.join(board_dir, "settings.json")) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {"syncedRetentionDays": 90, "deletedArchived": [],
                "deletedArchivedCount": 0, "ticketPrefix": DEFAULT_TICKET_PREFIX,
                "selectedModel": "", "favoriteModels": []}
    try:
        days = int(data.get("syncedRetentionDays", 90))
    except (TypeError, ValueError):
        days = 90
    deleted = data.get("deletedArchived", [])
    # back-compat: old int count with no records
    if isinstance(deleted, int):
        deleted = []
    if not isinstance(deleted, list):
        deleted = []
    try:
        prefix = normalize_ticket_prefix(data.get("ticketPrefix", DEFAULT_TICKET_PREFIX))
    except ValueError:
        prefix = DEFAULT_TICKET_PREFIX
    selected_model = str(data.get("selectedModel", "") or "").strip()
    favorite_models = normalize_favorite_models(data.get("favoriteModels", []))
    return {"syncedRetentionDays": max(0, days),
            "deletedArchived": deleted,
            "deletedArchivedCount": len(deleted),
            "ticketPrefix": prefix,
            "selectedModel": selected_model,
            "favoriteModels": favorite_models}


# settings.json is read-modify-written by concurrent request threads; one lock
# keeps a model selection from clobbering a retention/ticket-prefix update.
_SETTINGS_LOCK = threading.Lock()


def save_board_settings(board_dir, days=None, ticketPrefix=None, selectedModel=None,
                        favoriteModels=None):
    """Persist settings, overriding only the fields given. Existing values
    (retention, deletedArchived, prefix, selected model, favorites) are preserved otherwise."""
    path = os.path.join(board_dir, "settings.json")
    with _SETTINGS_LOCK:
        try:
            with open(path) as f:
                prev = json.load(f)
            if not isinstance(prev, dict):
                prev = {}
        except (OSError, ValueError, TypeError):
            prev = {}
        if days is None:
            try:
                days = int(prev.get("syncedRetentionDays", 90))
            except (TypeError, ValueError):
                days = 90
        days = max(0, int(days))
        deleted = prev.get("deletedArchived", [])
        if isinstance(deleted, int) or not isinstance(deleted, list):
            deleted = []
        if ticketPrefix is None:
            try:
                ticketPrefix = normalize_ticket_prefix(
                    prev.get("ticketPrefix", DEFAULT_TICKET_PREFIX))
            except ValueError:
                ticketPrefix = DEFAULT_TICKET_PREFIX
        else:
            ticketPrefix = normalize_ticket_prefix(ticketPrefix)
        if selectedModel is None:
            selectedModel = str(prev.get("selectedModel", "") or "").strip()
        else:
            selectedModel = str(selectedModel or "").strip()
        if favoriteModels is None:
            favoriteModels = normalize_favorite_models(prev.get("favoriteModels", []))
        else:
            favoriteModels = normalize_favorite_models(favoriteModels)
        with open(path, "w") as f:
            json.dump({"syncedRetentionDays": days,
                       "ticketPrefix": ticketPrefix,
                       "selectedModel": selectedModel,
                       "favoriteModels": favoriteModels,
                       "deletedArchived": deleted,
                       "updated": datetime.now(timezone.utc).isoformat()}, f, indent=2)
    return {"syncedRetentionDays": days, "ticketPrefix": ticketPrefix,
            "selectedModel": selectedModel, "favoriteModels": favoriteModels,
            "deletedArchived": deleted, "deletedArchivedCount": len(deleted)}


def record_deleted_archived(board_dir, records):
    """Persist deleted archived records so the modal keeps them with a
    'file deleted' indication. File deletes only remove the file."""
    if not records:
        return 0
    path = os.path.join(board_dir, "settings.json")
    with _SETTINGS_LOCK:
        try:
            with open(path) as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        deleted = data.get("deletedArchived", [])
        if isinstance(deleted, int) or not isinstance(deleted, list):
            deleted = []
        seen = {r.get("id") for r in deleted if isinstance(r, dict)}
        for r in records:
            if r.get("id") not in seen:
                deleted.append(r)
                seen.add(r.get("id"))
        data["deletedArchived"] = deleted[-200:]
        data["updated"] = datetime.now(timezone.utc).isoformat()
        if "syncedRetentionDays" not in data:
            data["syncedRetentionDays"] = 90
        try:
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass
        return len(data["deletedArchived"])


def bump_deleted_archived(board_dir, n=1):
    return record_deleted_archived(
        board_dir, [{"id": "?", "title": "", "n": n,
                     "deletedAt": datetime.now(timezone.utc).isoformat()}
                    for _ in range(max(0, n))])


def card_meta(tid, text):
    """id/title/goal/synced snapshot for a deleted archived record."""
    tm = re.search(r"^#\s*" + TICKET_ID + r"\s*-\s*(.+)$", text, re.M)
    gm = re.search(r"(?m)^-\s*Goal:[ \t]*(.*)$", text)
    return {"id": tid,
            "title": tm.group(1).strip() if tm else tid,
            "goal": gm.group(1).strip() if gm else "",
            "synced": False,
            "deletedAt": datetime.now(timezone.utc).isoformat()}


def prune_synced(board_dir):
    """Delete archived+synced MD files past retention. Returns [ids]."""
    days = load_board_settings(board_dir)["syncedRetentionDays"]
    if days <= 0:
        return []
    cutoff = time.time() - days * 86400
    specs_text = ""
    try:
        specs_path = os.path.join(os.path.dirname(os.path.abspath(board_dir)), "specs.md")
        if os.path.exists(specs_path):
            with open(specs_path) as f:
                specs_text = f.read()
    except OSError:
        pass
    removed = []
    for p in glob.glob(os.path.join(board_dir, "*.md")):
        m = re.match(r"(" + TICKET_ID + r")", os.path.basename(p))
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
            meta = card_meta(tid, text)
            meta["synced"] = True
            try:
                os.remove(p)
                removed.append(meta)
            except OSError:
                pass
    if removed:
        record_deleted_archived(board_dir, removed)
        try:
            resync_board(board_dir)
        except RuntimeError:
            pass
    return [r["id"] for r in removed]


def next_task_id(board_dir=None):
    d = os.path.abspath(board_dir) if board_dir else KANBAN_DIR
    prefix = load_board_settings(d)["ticketPrefix"]
    # Each prefix has its own sequence: a prefix change starts that prefix at 0
    # (e.g. last T-000100, prefix CAN -> CAN-000000).
    best = -1
    for p in glob.glob(os.path.join(d, prefix + "-*.md")):
        m = re.match(re.escape(prefix) + r"-(\d+)", os.path.basename(p))
        if m:
            best = max(best, int(m.group(1)))
    done_path = os.path.join(d, "DONE.md")
    try:
        with open(done_path) as f:
            for m in re.finditer(re.escape(prefix) + r"-(\d+)", f.read()):
                best = max(best, int(m.group(1)))
    except OSError:
        pass
    return "%s-%06d" % (prefix, best + 1)
PROJECTS_ROOT = os.environ.get("PROJECTS_ROOT", "/projects")
HOST_PREFIX = "/Volumes/PANDORA/PROJECTS"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def load_projects():
    try:
        with open(PROJECTS_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"updated": None, "projects": []}


def dir_exists(directory):
    """True if the host directory exists (via the /projects mount when present)."""
    candidates = [directory]
    if directory.startswith(HOST_PREFIX):
        candidates.append(os.path.join(
            PROJECTS_ROOT, directory[len(HOST_PREFIX):].lstrip("/")))
    if os.path.isdir(PROJECTS_ROOT):
        if any(os.path.isdir(c) for c in candidates):
            return True
        return False
    return True  # mount absent (local dev): skip existence check



def send_json(handler, status, obj):
    body = json.dumps(obj).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                        ".webmanifest": "application/manifest+json"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/models":
            return send_json(self, 200, load_models())
        if parsed.path == "/api/sweep-status":
            return send_json(self, 200, sweep_status())
        if parsed.path == "/api/settings":
            d = self.board_dir()
            if d is None:
                return
            return send_json(self, 200, load_board_settings(d))
        if parsed.path == "/api/tasks/search":
            q = parse_qs(parsed.query).get("q", [""])[0]
            return self.search_tasks(q)
        m = re.fullmatch(r"/api/projects/([A-Za-z0-9][A-Za-z0-9._-]{0,63})/board", parsed.path)
        if m:
            return self.project_board(m.group(1))
        m = re.fullmatch(r"/api/projects/([A-Za-z0-9][A-Za-z0-9._-]{0,63})/specs", parsed.path)
        if m:
            return self.project_specs(m.group(1))
        if parsed.path == "/board.html":
            return send_json(self, 410, {"error": "board.html retired; use /"})
        target = os.path.join(ROOT, parsed.path.lstrip("/"))
        if not os.path.isfile(target) and not parsed.path.startswith("/api"):
            self.path = "/index.html"
        return super().do_GET()

    @staticmethod
    def resolve_project_dir(directory):
        # shortcut: same HOST_PREFIX -> PROJECTS_ROOT mapping as sync_task
        if directory.startswith(HOST_PREFIX) and os.path.isdir(PROJECTS_ROOT):
            return os.path.join(
                PROJECTS_ROOT, directory[len(HOST_PREFIX):].lstrip("/"))
        return directory

    def board_dir(self):
        # Board scope for this request: ?project=<id> selects a registered
        # project (its kanban/ is created on demand); absent means local.
        qs = parse_qs(urlparse(self.path).query)
        pid = (qs.get("project") or [""])[0].strip()
        if not pid:
            return KANBAN_DIR
        if not ID_RE.match(pid):
            send_json(self, 400, {"error": "invalid project id: " + pid})
            return None
        proj = next((p for p in load_projects().get("projects", [])
                     if p.get("id") == pid), None)
        if not proj:
            send_json(self, 404, {"error": "unknown project: " + pid})
            return None
        directory = self.resolve_project_dir(proj.get("directory") or "")
        try:
            if os.path.samefile(directory, ROOT):
                return KANBAN_DIR
        except OSError:
            pass
        try:
            return ensure_board(os.path.join(directory, "kanban"))
        except RuntimeError as ex:
            send_json(self, 500, {"error": str(ex)})
            return None

    def project_board(self, pid):
        # Board data for any registered project; kanban/ is initialized
        # on first view so even empty directories work. All boards are
        # fully managed (queue/steer/add/delete/sync enabled).
        proj = next((p for p in load_projects().get("projects", [])
                     if p.get("id") == pid), None)
        if not proj:
            return send_json(self, 404, {"error": "unknown project: " + pid})
        directory = self.resolve_project_dir(proj.get("directory") or "")
        try:
            if os.path.samefile(directory, ROOT):
                board_dir = KANBAN_DIR
            else:
                board_dir = ensure_board(os.path.join(directory, "kanban"))
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        except OSError:
            return send_json(self, 404, {"error": "board unavailable for project: " + pid})
        board_path = os.path.join(board_dir, "board.json")
        try:
            prune_synced(board_dir)
            with open(board_path) as f:
                board = json.load(f)
        except (OSError, ValueError):
            return send_json(self, 404, {"error": "board unavailable for project: " + pid})
        reap_dead_badges(pid, board_path, board)
        return send_json(self, 200, {"id": pid, "local": True, "board": board})

    def project_specs(self, pid):
        # Read-only specs.md content for a registered project (sync artifact).
        proj = next((p for p in load_projects().get("projects", [])
                     if p.get("id") == pid), None)
        if not proj:
            return send_json(self, 404, {"error": "unknown project: " + pid})
        directory = self.resolve_project_dir(proj.get("directory") or "")
        try:
            if os.path.samefile(directory, ROOT):
                directory = ROOT
        except OSError:
            pass
        specs_path = os.path.join(directory, "specs.md")
        try:
            with open(specs_path, encoding="utf-8") as f:
                content = f.read()
            return send_json(self, 200, {"project": pid, "path": "specs.md", "exists": True, "content": content})
        except FileNotFoundError:
            return send_json(self, 200, {"project": pid, "path": "specs.md", "exists": False, "content": ""})
        except OSError as ex:
            return send_json(self, 500, {"error": str(ex)})

    def search_tasks(self, q):
        q = (q or "").strip()
        if not q:
            return send_json(self, 200, {"q": q, "results": []})
        d = self.board_dir()
        if d is None:
            return
        board_path = os.path.join(d, "board.json")
        try:
            with open(board_path) as f:
                board = json.load(f)
        except (OSError, ValueError):
            return send_json(self, 404, {"error": "board unavailable"})
        tasks = board.get("tasks", [])
        store = TicketStore()
        store.index_cards(tasks)
        results = store.search(q)
        return send_json(self, 200, {"q": q, "results": results})

    def do_DELETE(self):
        # Remove from the registry only. The directory on disk is untouched.
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "tasks" and parts[3] == "trigger":
            if not re.fullmatch(TICKET_ID, parts[2]):
                return send_json(self, 400, {"error": "invalid task id"})
            return self.clear_trigger(parts[2])
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "tasks":
            if not re.fullmatch(TICKET_ID, parts[2]):
                return send_json(self, 400, {"error": "invalid task id"})
            return self.delete_task(parts[2])
        if len(parts) != 3 or parts[0] != "api" or parts[1] != "projects":
            return send_json(self, 404, {"error": "not found"})
        pid = parts[2]
        if not ID_RE.match(pid):
            return send_json(self, 400, {"error": "invalid project id"})
        store = load_projects()
        before = len(store.get("projects", []))
        store["projects"] = [p for p in store.get("projects", [])
                              if p.get("id") != pid]
        if len(store["projects"]) == before:
            return send_json(self, 404, {"error": "project not registered: " + pid})
        store["updated"] = datetime.now(timezone.utc).isoformat()
        with open(PROJECTS_FILE, "w") as f:
            json.dump(store, f, indent=2)
        return send_json(self, 200, {"removed": pid})

    def do_PATCH(self):
        # Update registry fields of one project. id/directory/board never change.
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) != 3 or parts[0] != "api" or parts[1] != "projects":
            return send_json(self, 404, {"error": "not found"})
        pid = parts[2]
        if not ID_RE.match(pid):
            return send_json(self, 400, {"error": "invalid project id"})
        data = self.read_json_body()
        if data is None:
            return send_json(self, 400, {"error": "invalid JSON"})
        if not isinstance(data, dict):
            return send_json(self, 400, {"error": "invalid JSON body"})
        name = str(data.get("name") or "").strip()
        if not name:
            return send_json(self, 400, {"error": "name is required"})
        description = str(data.get("description") or "").strip()
        store = load_projects()
        entry = next((p for p in store.get("projects", []) if p.get("id") == pid), None)
        if entry is None:
            return send_json(self, 404, {"error": "project not registered: " + pid})
        entry["name"] = name
        entry["description"] = description
        store["updated"] = datetime.now(timezone.utc).isoformat()
        with open(PROJECTS_FILE, "w") as f:
            json.dump(store, f, indent=2)
        return send_json(self, 200, entry)

    def task_path(self, tid, board_dir=None):
        d = os.path.abspath(board_dir) if board_dir else KANBAN_DIR
        for p in glob.glob(os.path.join(d, tid + "-*.md")):
            return p
        return None

    def submit_answers(self, tid):
        # User answers to planner questions: recorded in the card, then the
        # planner auto-resumes via trigger to incorporate them.
        d = self.board_dir()
        if d is None:
            return
        data = self.read_json_body()
        if data is None:
            return send_json(self, 400, {"error": "invalid JSON"})
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        given = data.get("answers")
        if not isinstance(given, dict) or not given:
            return send_json(self, 400, {"error": "answers object required"})
        clean = {}
        for qid, text in given.items():
            if not re.fullmatch(r"Q\d+", str(qid)):
                return send_json(self, 400, {"error": "bad question id: " + str(qid)})
            text = str(text).strip().replace("\n", " ")[:500]
            if text:
                clean[str(qid)] = text
        if not clean:
            return send_json(self, 400, {"error": "no usable answers"})
        with open(path) as f:
            card = f.read()
        if "- Questions:" not in card:
            return send_json(self, 400, {"error": "task has no questions"})
        qsec = card.split("- Questions:", 1)[1]
        if "- Answers:" in qsec:
            qsec = qsec.split("- Answers:", 1)[0]
        asked = set(re.findall(r"(?m)^\s*-\s*\[(Q\d+)\]", qsec))
        unknown = [q for q in clean if q not in asked]
        if unknown:
            return send_json(self, 400, {"error": "unknown question(s): " + ", ".join(sorted(unknown))})
        if not re.search(r"(?m)^-\s*Answers:", card):
            card = card.rstrip("\n") + "\n- Answers:\n"
        # Edit ONLY inside the Answers block: it runs from the
        # "- Answers:" line to the next top-level "- Key:" line or EOF.
        # (Unscoped replacement once corrupted a Questions section.)
        lines = card.split("\n")
        try:
            astart = next(i for i, l in enumerate(lines)
                           if re.match(r"^-\s*Answers:", l))
        except StopIteration:
            return send_json(self, 500, {"error": "answers section lost"})
        aend = len(lines)
        for i in range(astart + 1, len(lines)):
            if re.match(r"^-\s*[A-Za-z]", lines[i]):
                aend = i
                break
        block = lines[astart + 1:aend]
        for qid, text in clean.items():
            pat = r"^\s*-\s*\[%s\].*$" % re.escape(qid)
            rep = "  - [%s] %s" % (qid, text)
            for i, l in enumerate(block):
                if re.match(pat, l):
                    block[i] = rep
                    break
            else:
                block.append(rep)
        lines[astart + 1:aend] = block
        with open(path, "w") as f:
            f.write("\n".join(lines))
        self.set_field_line(path, "Hold", "")
        self.set_trigger_line(path, "kanban-planner")
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "answered": sorted(clean)})

    def steer_task(self, tid):
        # Steer prompt: stored on card. Stuck (>=12) gets timeline-first reset.
        d = self.board_dir()
        if d is None:
            return
        data = self.read_json_body()
        if data is None:
            return send_json(self, 400, {"error": "invalid JSON"})
        prompt = str((data or {}).get("prompt", "")).strip().replace("\n", " ")[:500]
        if not prompt:
            return send_json(self, 400, {"error": "prompt is required"})
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        state = self.task_state(path)
        if state == "Done":
            return send_json(self, 409, {"error": "steer not allowed for state: " + state})
        with open(path) as f:
            card = f.read()
        m = re.search(r"(?m)^-\s*Auto rounds:[ \t]*(.*)$", card)
        try:
            rounds = int((m.group(1).strip() if m else "0") or 0)
        except ValueError:
            rounds = 0
        max_rounds = 12
        stuck = rounds >= max_rounds
        if stuck:
            # log timeline event FIRST
            tm = re.search(r"(?m)^-\s*Timeline:[ \t]*(.*)$", card)
            raw = tm.group(1).strip() if tm else ""
            try:
                events = json.loads(raw) if raw else []
                if not isinstance(events, list):
                    events = []
            except Exception:
                events = []
            events.append({"at": datetime.now(timezone.utc).isoformat(),
                           "event": "Reached 12/12 auto rounds (needs human)"})
            self.set_field_line(path, "Timeline", json.dumps(events, ensure_ascii=False))
        # User steer resets rounds to 0/12 and re-queues next agent
        self.set_field_line(path, "Auto rounds", "0")
        self.set_field_line(path, "Hold", "")
        self.set_field_line(path, "Last", "")
        agent = NEXT_AGENT.get(state, "")
        if agent:
            self.set_trigger_line(path, agent)
        else:
            self.set_trigger_line(path, "", stamp=False)
        # Append steer (do not replace history)
        with open(path) as f:
            text = f.read()
        text = text.rstrip("\n") + "\n- Steer: " + prompt + "\n"
        with open(path, "w") as f:
            f.write(text)
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "steer": prompt, "reset": True, "state": state, "agent": agent, "trigger": agent})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/tasks":
            return self.create_task()
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/trigger", path)
        if m:
            return self.set_trigger(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/stop", path)
        if m:
            return self.stop_task(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/restart", path)
        if m:
            return self.restart_task(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/sync", path)
        if m:
            return self.sync_task(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/archive", path)
        if m:
            return self.archive_task(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/answers", path)
        if m:
            return self.submit_answers(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/steer", path)
        if m:
            return self.steer_task(m.group(1))
        m = re.fullmatch(r"/api/tasks/(" + TICKET_ID + r")/edit", path)
        if m:
            return self.edit_task(m.group(1))
        if path == "/api/settings":
            d = self.board_dir()
            if d is None:
                return
            data = self.read_json_body()
            if data is None:
                return send_json(self, 400, {"error": "invalid JSON"})
            kwargs = {}
            if "syncedRetentionDays" in data:
                kwargs["days"] = data.get("syncedRetentionDays")
            if "ticketPrefix" in data:
                kwargs["ticketPrefix"] = data.get("ticketPrefix")
            if "favoriteModels" in data:
                if not isinstance(data.get("favoriteModels"), list):
                    return send_json(self, 400, {"error": "favoriteModels must be a list"})
                kwargs["favoriteModels"] = data.get("favoriteModels")
            try:
                saved = save_board_settings(d, **kwargs)
            except (TypeError, ValueError) as ex:
                msg = "syncedRetentionDays must be a number"
                if "ticketPrefix" in kwargs:
                    msg = str(ex) if isinstance(ex, ValueError) else msg
                return send_json(self, 400, {"error": msg})
            return send_json(self, 200, saved)
        if path == "/api/models":
            d = self.board_dir()
            if d is None:
                return
            data = self.read_json_body()
            if data is None:
                return send_json(self, 400, {"error": "invalid JSON"})
            selected = str(data.get("selected", "")).strip()
            models = load_models()
            if selected not in models["defaults"]:
                return send_json(self, 400, {"error": "unknown model: " + selected})
            try:
                save_board_settings(d, selectedModel=selected)
            except OSError as ex:
                return send_json(self, 500, {"error": "cannot save model: %s" % ex})
            return send_json(self, 200, {"defaults": models["defaults"], "selected": selected})
        if path != "/api/projects":
            return send_json(self, 404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return send_json(self, 400, {"error": "invalid JSON"})
        directory = (data.get("directory") or "").strip().rstrip("/")
        name = (data.get("name") or "").strip()
        description = (data.get("description") or "").strip()
        pid = os.path.basename(directory)
        # shortcut: validation + the store update it forces
        if not directory.startswith("/") or not ID_RE.match(pid):
            return send_json(self, 400, {"error": "directory must be an absolute path with a safe name"})
        if directory.startswith(HOST_PREFIX):
            # 1 directory = 1 project: create the folder when the user picks
            # a name that does not exist yet (browser pickers hide real paths).
            # normpath + containment: basename-only checks cannot catch .. in
            # the middle of the path, which would escape PROJECTS_ROOT.
            # Reject .. segments outright: normpath would collapse a/../b
            # back inside the root and hide the traversal attempt.
            suffix = directory[len(HOST_PREFIX):].lstrip("/")
            if ".." in suffix.split(os.sep):
                return send_json(self, 400, {"error": "directory escapes the projects root: .. segments are not allowed"})
            target = os.path.normpath(os.path.join(PROJECTS_ROOT, suffix))
            root = os.path.normpath(PROJECTS_ROOT)
            if target != root and not target.startswith(root + os.sep):
                return send_json(self, 400, {"error": "directory escapes the projects root"})
            try:
                os.makedirs(target, exist_ok=True)
            except OSError as ex:
                return send_json(self, 500, {"error": "cannot create directory: %s" % ex})
        elif not dir_exists(directory):
            return send_json(self, 400, {"error": "directory does not exist: " + directory})
        store = load_projects()
        if any(p.get("id") == pid for p in store.get("projects", [])):
            return send_json(self, 409, {"error": "project already registered: " + pid})
        # Every project gets a managed kanban/ (initialized even for empty dirs).
        try:
            if directory.startswith(HOST_PREFIX):
                ensure_board(os.path.join(target, "kanban"))
            else:
                ensure_board(os.path.join(directory, "kanban"))
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        entry = {"id": pid, "name": name or pid,
                 "description": description, "directory": directory}
        store.setdefault("projects", []).append(entry)
        store["updated"] = datetime.now(timezone.utc).isoformat()
        with open(PROJECTS_FILE, "w") as f:
            json.dump(store, f, indent=2)
        return send_json(self, 201, entry)

    def read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return None

    @staticmethod
    def _task_file_by_id(kanban_dir, tid):
        matches = glob.glob(os.path.join(kanban_dir, "%s-*.md" % tid))
        if matches:
            return matches[0]
        try:
            prefix, num = tid.split("-", 1)
            n = int(num)
        except ValueError:
            return None
        prefix = prefix.upper()
        # Match on (prefix, number), never number alone: BUG-1 and T-1 differ.
        for p in glob.glob(os.path.join(kanban_dir, "*-*.md")):
            m = re.match(r"([A-Za-z][A-Za-z0-9]*)-(\d+)-", os.path.basename(p))
            if m and m.group(1).upper() == prefix and int(m.group(2)) == n:
                return p
        return None

    @staticmethod
    def normalize_blocked_by(value, kanban_dir, self_tid=None):
        if value is None:
            return ""
        if isinstance(value, list):
            parts = value
        elif isinstance(value, str):
            parts = value.split(",")
        else:
            raise ValueError("blockedBy must be a string or list")
        out = []
        seen = set()
        for raw in parts:
            s = str(raw).strip()
            if not s:
                continue
            m = re.fullmatch(r"([A-Za-z][A-Za-z0-9]*)-(\d+)", s)
            if not m:
                raise ValueError("invalid blocker id: %s" % s)
            tid = "%s-%06d" % (m.group(1).upper(), int(m.group(2)))
            if self_tid and tid == self_tid:
                raise ValueError("self-reference: %s" % tid)
            if not Handler._task_file_by_id(kanban_dir, tid):
                raise ValueError("unknown blocker id: %s" % tid)
            if tid not in seen:
                seen.add(tid)
                out.append(tid)
        return ", ".join(out)

    def create_task(self):
        # Add-backlog modal target: writes the task card, rebuilds the board.
        d = self.board_dir()
        if d is None:
            return
        data = self.read_json_body()
        if data is None:
            return send_json(self, 400, {"error": "invalid JSON"})
        title = (data.get("title") or "").strip()
        goal = (data.get("goal") or "").strip()
        ac = [a.strip() for a in (data.get("ac") or []) if a.strip()]
        if not title and not goal:
            return send_json(self, 400, {"error": "title or goal is required"})
        try:
            blocked_by = self.normalize_blocked_by(data.get("blockedBy"), d)
        except ValueError as ex:
            return send_json(self, 400, {"error": str(ex)})
        # max existing id for the configured prefix across kanban/ and DONE.md
        prefix = load_board_settings(d)["ticketPrefix"]
        best = -1
        for p in glob.glob(os.path.join(d, prefix + "-*.md")):
            m = re.match(re.escape(prefix) + r"-(\d+)", os.path.basename(p))
            if m:
                best = max(best, int(m.group(1)))
        done_path = os.path.join(d, "DONE.md")
        try:
            with open(done_path) as f:
                for m in re.finditer(re.escape(prefix) + r"-(\d+)", f.read()):
                    best = max(best, int(m.group(1)))
        except OSError:
            pass
        slug_source = title or goal
        slug = re.sub(r"[^a-z0-9]+", "-", slug_source.lower()).strip("-")[:40] or "task"
        if not title:
            title = "Untitled"
        # atomic O_CREAT|O_EXCL open loop, bounded retries
        for attempt in range(100):
            tid = "%s-%06d" % (prefix, best + 1 + attempt)
            path = os.path.join(d, "%s-%s.md" % (tid, slug))
            try:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            except FileExistsError:
                continue
            lines = ["# %s - %s" % (tid, title), "",
                     "- State: Backlog", "- Type:", "- Trigger:", "- Hold:", "- Model:", "- Owner chain:",
                     "- Planner runs: 0", "- Challenger runs: 0",
                     "- Auto rounds: 0", "- Last:",
                     "- Picked up at:", "- First challenged at:", "- Done at:",
                     "- Picked up by:", "- First challenged by:",
                     "- Updated at: %s" % datetime.now(timezone.utc).isoformat(),
                     "- Goal: %s" % goal,
                     "- Blocked by: %s" % blocked_by,
                     "- Acceptance criteria:"]
            lines += ["  - [ ] %s" % a for a in ac] or ["  - [ ] TBD"]
            lines += ["- Plan: (filled by Planner)",
                      "- Challenger verdict: (filled by Challenger)",
                      "- Implementation notes: (filled by Editor)",
                      "- Review findings: (filled by Reviewer)",
                      "- Done: (date + outcome, filled on Done)", ""]
            with os.fdopen(fd, "w") as f:
                f.write("\n".join(lines))
            try:
                resync_board(d)
            except RuntimeError as ex:
                return send_json(self, 500, {"error": str(ex)})
            return send_json(self, 201, {"id": tid, "title": title})
        return send_json(self, 409, {"error": "task already exists: %s-%06d" % (prefix, best + 1)})

    def edit_task(self, tid):
        # Backlog-only edit: updates core fields, preserves runner metadata.
        d = self.board_dir()
        if d is None:
            return
        data = self.read_json_body()
        if data is None:
            return send_json(self, 400, {"error": "invalid JSON"})
        title = (data.get("title") or "").strip()
        goal = (data.get("goal") or "").strip()
        ac = [a.strip() for a in (data.get("ac") or []) if a.strip()]
        if not title:
            return send_json(self, 400, {"error": "title is required"})
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        if self.task_state(path) != "Backlog":
            return send_json(self, 409, {"error": "edit allowed only in Backlog"})
        if "blockedBy" in data:
            try:
                blocked_by = self.normalize_blocked_by(data.get("blockedBy"), d, self_tid=tid)
            except ValueError as ex:
                return send_json(self, 400, {"error": str(ex)})
        else:
            blocked_by = None
        with open(path) as f:
            text = f.read()
        # Title: first heading line.
        text, n = re.subn(r"(?m)^#\s*" + TICKET_ID + r"\s+-\s+.*$", "# %s - %s" % (tid, title), text, count=1)
        if n == 0:
            text = "# %s - %s\n%s" % (tid, title, text)
        # Goal field.
        goal_line = "- Goal: %s" % goal
        if re.search(r"(?m)^-\s*Goal:", text):
            text = re.sub(r"(?m)^-\s*Goal:.*$", goal_line, text)
        else:
            text = text.rstrip("\n") + "\n" + goal_line + "\n"
        # Blocked by field (explicit key only).
        if blocked_by is not None:
            bb_line = "- Blocked by: %s" % blocked_by
            if re.search(r"(?m)^-\s*Blocked by:", text):
                text = re.sub(r"(?m)^-\s*Blocked by:.*$", bb_line, text)
            else:
                # insert after Goal for stable ordering
                text = re.sub(r"(?m)^(-\s*Goal:.*$)", r"\1\n" + bb_line, text, count=1)
        # Acceptance criteria block: replace until next top-level "- " field.
        # Preserve existing [x] marks for unchanged items (matched in order).
        existing = {}
        m_ac = re.search(r"(?m)^-\s*Acceptance criteria:\s*\n((?:[ \t]+- \[[ xX]\][^\n]*\n?)*)", text)
        if m_ac:
            for line in m_ac.group(1).splitlines():
                mm = re.match(r"\s*-\s*\[([ xX])\]\s*(.+)$", line)
                if mm:
                    existing.setdefault(mm.group(2).strip(), []).append(mm.group(1).lower() == "x")
        ac_lines = []
        for a in ac:
            marks = existing.get(a)
            done = marks.pop(0) if marks else False
            ac_lines.append("  - [%s] %s" % ("x" if done else " ", a))
        ac_lines = ac_lines or ["  - [ ] TBD"]
        ac_block = "- Acceptance criteria:\n" + "\n".join(ac_lines)
        if re.search(r"(?m)^-\s*Acceptance criteria:\s*$", text):
            text = re.sub(
                r"(?m)^-\s*Acceptance criteria:\s*\n(?:[ \t]+- \[[ xX]\][^\n]*\n?)*",
                ac_block + "\n",
                text,
                count=1,
            )
        else:
            text = text.rstrip("\n") + "\n" + ac_block + "\n"
        # Updated at.
        uline = "- Updated at: %s" % datetime.now(timezone.utc).isoformat()
        if re.search(r"(?m)^-\s*Updated at:", text):
            text = re.sub(r"(?m)^-\s*Updated at:.*$", uline, text)
        else:
            text = text.rstrip("\n") + "\n" + uline + "\n"
        with open(path, "w") as f:
            f.write(text)
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "title": title})

    def set_trigger(self, tid):
        # Manual agent trigger: flags the card for the agent owning the
        # next gate (also clears any auto-request hold). The sweep consumes
        # the flag headlessly; the web UI never invokes subagents directly.
        # Blocked cards are rejected here too: the sweep would only leave
        # them queued, so fail fast with the pending blockers named.
        d = self.board_dir()
        if d is None:
            return
        data = self.read_json_body()
        if data is None:
            return send_json(self, 400, {"error": "invalid JSON"})
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        agent = (data.get("agent") or NEXT_AGENT.get(self.task_state(path)) or "").strip()
        if agent not in NEXT_AGENT.values():
            return send_json(self, 400, {"error": "unknown agent: " + agent})
        if agent != NEXT_AGENT.get(self.task_state(path)):
            return send_json(self, 409, {"error": "%s does not own the next gate for %s" % (agent, tid)})
        pending = self._pending_blockers(d, path)
        if pending:
            return send_json(self, 409, {"error": "%s is blocked by %s" % (tid, ", ".join(pending))})
        self.set_field_line(path, "Hold", "")
        self.set_trigger_line(path, agent)
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "trigger": agent})

    @staticmethod
    def _is_synced(board_dir, tid):
        try:
            specs_path = os.path.join(
                os.path.dirname(os.path.abspath(board_dir)), "specs.md")
            with open(specs_path) as f:
                specs_text = f.read()
        except OSError:
            return False
        return tid in specs_text or ("(%s)" % tid) in specs_text

    @staticmethod
    def task_state(path):
        with open(path) as f:
            for line in f:
                m = re.match(r"^-\s*State:[ \t]*(.*)$", line)
                if m:
                    return m.group(1).strip()
        return "Backlog"

    @staticmethod
    def _pending_blockers(board_dir, path):
        # Blocker ids whose cards are not Done. Missing/unreadable cards
        # count as pending (same fail-closed rule as the sweep scripts).
        try:
            with open(path) as f:
                text = f.read()
        except OSError:
            return []
        m = re.search(r"(?m)^-\s*Blocked by:[ \t]*(.*)$", text)
        raw = m.group(1).strip() if m else ""
        ids = [p.strip() for p in raw.split(",") if p.strip()] if raw else []
        pending = []
        for bid in ids:
            matches = glob.glob(os.path.join(board_dir, bid + "-*.md"))
            state = ""
            if matches:
                try:
                    with open(matches[0]) as f:
                        for line in f:
                            sm = re.match(r"^-\s*State:[ \t]*(.*)$", line)
                            if sm:
                                state = sm.group(1).strip()
                                break
                except OSError:
                    pass
            if state != "Done":
                pending.append(bid)
        return pending

    @staticmethod
    def set_field_line(path, name, value):
        with open(path) as f:
            text = f.read()
        line = "- %s:%s" % (name, (" " + value) if value else "")
        if re.search(r"(?m)^-\s*" + re.escape(name) + r":", text):
            text = re.sub(r"(?m)^-\s*" + re.escape(name) + r":.*$", lambda m: line, text)
        else:
            text = line + "\n" + text
        if name != "Updated at":
            uline = "- Updated at: %s" % datetime.now(timezone.utc).isoformat()
            if re.search(r"(?m)^-\s*Updated at:", text):
                text = re.sub(r"(?m)^-\s*Updated at:.*$", uline, text)
            else:
                text = text.rstrip("\n") + "\n" + uline + "\n"
        with open(path, "w") as f:
            f.write(text)

    @classmethod
    def set_trigger_line(cls, path, agent, stamp=True):
        cls.set_field_line(path, "Trigger", agent)
        if agent:
            cls.set_field_line(path, "Hold", "")  # explicit Run overrides hold
            if stamp:
                from datetime import datetime as _dt, timezone as _tz
                cls.set_field_line(path, "Queued at", _dt.now(_tz.utc).isoformat())
        else:
            cls.set_field_line(path, "Queued at", "")

    def clear_trigger(self, tid):
        # Cancel: clears the flag and holds auto-request for this agent.
        # A manual Run releases the hold.
        d = self.board_dir()
        if d is None:
            return
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        cur = ""
        with open(path) as f:
            for line in f:
                m = re.match(r"^-\s*Trigger:[ \t]*(.*)$", line)
                if m:
                    cur = m.group(1).strip()
        self.set_field_line(path, "Trigger", "")
        self.set_field_line(path, "Queued at", "")
        if cur:
            self.set_field_line(path, "Hold", cur)
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "trigger": None})

    @staticmethod
    def _queue_target(state):
        # (state_to_set, agent_to_queue) for returning a task to queue.
        # Keep card in place for review (same as Planned); Done is not queueable.
        agent = NEXT_AGENT.get(state)
        return (state, agent) if agent else (None, None)

    @staticmethod
    def _idle_task_in_board(tid, board_dir=None):
        d = os.path.abspath(board_dir) if board_dir else KANBAN_DIR
        board_path = os.path.join(d, "board.json")
        try:
            with open(board_path) as f:
                board = json.load(f)
        except (OSError, ValueError):
            return
        changed = False
        for a in board.get("agents", []):
            if a.get("task") == tid:
                a["status"] = "idle"
                a["task"] = None
                a["lastAction"] = "Stopped %s" % tid
                changed = True
        if changed:
            with open(board_path, "w") as f:
                json.dump(board, f, indent=2)

    @staticmethod
    def _clear_task_lock(tid):
        # Per-project names (kanban-task-<pid>-<tid>.lock) plus the legacy
        # pre-rename name: clear every match so stop/restart always unlocks.
        for pat in ("/tmp/kanban-task-*-%s.lock", "/tmp/kanban-task-%s.lock"):
            for lock in glob.glob(pat % tid):
                try:
                    os.rmdir(lock)
                except OSError:
                    pass

    def stop_task(self, tid):
        # Stop processing and return to queue.
        d = self.board_dir()
        if d is None:
            return
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        state = self.task_state(path)
        if state == "Done":
            return send_json(self, 409, {"error": "cannot stop a Done task"})
        qstate, agent = self._queue_target(state)
        if not agent:
            return send_json(self, 409, {"error": "task has no queueable agent in state: " + state})
        self._clear_task_lock(tid)
        self._idle_task_in_board(tid, d)
        if qstate and qstate != state:
            self.set_field_line(path, "State", qstate)
        self.set_field_line(path, "Hold", "")
        self.set_trigger_line(path, agent)
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "state": qstate, "trigger": agent})

    def restart_task(self, tid):
        # Rerun the process with the updated (current selected) model.
        d = self.board_dir()
        if d is None:
            return
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        state = self.task_state(path)
        if state == "Done":
            # Re-run a Done ticket from Planned: unarchive, reset, queue challenger.
            self._clear_task_lock(tid)
            self._idle_task_in_board(tid, d)
            self.set_field_line(path, "State", "Planned")
            self.set_field_line(path, "Archived", "")
            self.set_field_line(path, "Model", "")
            self.set_field_line(path, "Hold", "")
            self.set_trigger_line(path, "kanban-challenger")
            try:
                resync_board(d)
            except RuntimeError as ex:
                return send_json(self, 500, {"error": str(ex)})
            return send_json(self, 200, {"id": tid, "state": "Planned",
                                         "trigger": "kanban-challenger", "model": "updated"})
        qstate, agent = self._queue_target(state)
        if not agent:
            return send_json(self, 409, {"error": "task has no queueable agent in state: " + state})
        self._clear_task_lock(tid)
        self._idle_task_in_board(tid, d)
        if qstate and qstate != state:
            self.set_field_line(path, "State", qstate)
        self.set_field_line(path, "Model", "")  # pickup will stamp current selected model
        self.set_field_line(path, "Hold", "")
        self.set_trigger_line(path, agent)
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "state": qstate, "trigger": agent, "model": "updated"})

    def delete_task(self, tid):
        # Delete a task card. Non-Done always allowed; Done allowed only
        # when archived (archive-only or synced cleanup deletes the MD file).
        d = self.board_dir()
        if d is None:
            return
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        with open(path) as f:
            card = f.read()
        am = re.search(r"(?m)^-\s*Archived:[ \t]*(.*)$", card)
        archived = (am.group(1).strip().lower() in ("yes", "true", "1")) if am else False
        try:
            check_deletable(self.task_state(path), archived=archived)
        except ValueError as ex:
            return send_json(self, 409, {"error": str(ex)})
        try:
            os.remove(path)
        except OSError as ex:
            return send_json(self, 500, {"error": "cannot delete task: %s" % ex})
        if archived:
            meta = card_meta(tid, card)
            sm2 = re.search(r"(?m)^-\s*State:[ \t]*(.*)$", card)
            meta["synced"] = self._is_synced(d, tid)
            record_deleted_archived(d, [meta])
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"deleted": tid})

    def archive_task(self, tid):
        # Done-only archive: set the card field the board parser carries.
        d = self.board_dir()
        if d is None:
            return
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        try:
            check_archivable(self.task_state(path))
        except ValueError as ex:
            return send_json(self, 409, {"error": str(ex)})
        self.set_field_line(path, "Archived", "yes")
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "archived": True})

    def sync_task(self, tid):
        d = self.board_dir()
        if d is None:
            return
        path = self.task_path(tid, d)
        if not path:
            return send_json(self, 404, {"error": "task not found: " + tid})
        state = self.task_state(path)
        if state != "Done":
            return send_json(self, 409, {"error": "sync allowed only for Done tasks (state=%s)" % state})
        data = self.read_json_body() or {}
        projects = load_projects().get("projects", [])
        if not projects:
            return send_json(self, 400, {"error": "no projects registered"})
        pid = (data.get("project") or projects[0].get("id")).strip()
        proj = next((p for p in projects if p.get("id") == pid), None)
        if not proj:
            return send_json(self, 400, {"error": "unknown project: " + str(pid)})
        directory = proj.get("directory")
        if directory.startswith(HOST_PREFIX):
            mapped = os.path.join(PROJECTS_ROOT, directory[len(HOST_PREFIX):].lstrip("/"))
            if os.path.isdir(PROJECTS_ROOT):
                directory = mapped
        os.makedirs(directory, exist_ok=True)
        specs_path = os.path.join(directory, "specs.md")
        with open(path) as f:
            card = f.read()
        title_m = re.search(r"^#\s*" + TICKET_ID + r"\s*-\s*(.+)$", card, re.M)
        if title_m:
            title = title_m.group(1).strip()
        else:
            m2 = re.search(r"^#\s*(.+)$", card, re.M)
            title = m2.group(1).strip() if m2 else tid
        # compact spec: only what the project HAS, not execution history
        gm = re.search(r"(?m)^-\s*Goal:[ \t]*(.*)$", card)
        goal = gm.group(1).strip() if gm else ""
        tm = re.search(r"(?m)^-\s*Type:[ \t]*(.*)$", card)
        typ = tm.group(1).strip() if tm else ""
        # AC block
        ac_items = []
        ac_block_m = re.search(r"(?m)^-\s*Acceptance criteria:\s*\n((?:[ \t]+- \[[ xX]\][^\n]*\n?)*)", card)
        if ac_block_m:
            for line in ac_block_m.group(1).splitlines():
                mm = re.match(r"\s*-\s*\[[ xX]\]\s*(.+)", line)
                if mm:
                    ac_items.append(mm.group(1).strip())
        if not goal and not ac_items:
            # fallback to title only
            goal = title
        # Option A: one canonical spec per feature — upsert by normalized feature base
        # "Toaster: auto-dismiss to 10s" and "Toaster" both map to base "toaster"
        def spec_base(t):
            return re.split(r"[:—]", t)[0].split(" - ")[0].strip().lower()
        base = spec_base(title)
        # canonical display title is the base capitalized (e.g. "Toaster")
        canon_title = re.split(r"[:—]", title)[0].split(" - ")[0].strip()
        # Build onboarding-style spec: guidance, not ticket transcript
        lines = ["## Spec: %s (%s)" % (canon_title, tid)]
        if typ:
            lines.append("- Type: %s" % typ)
        if goal:
            lines.append("- Intent: %s" % goal)
        if ac_items:
            lines.append("- Capabilities (what the project now has):")
            for a in ac_items:
                lines.append("  - %s" % a)
        else:
            lines.append("- Capabilities: TBD")
        lines.append("- For onboarding agents:")
        lines.append("  - Read this entry + §1-6 above before planning.")
        lines.append("  - Follow gates in §5 for this feature; verify as in §2.")
        lines.append("  - Source: %s" % tid)
        section = "\n".join(lines) + "\n"
        # upsert by ticket id (support both old and new heading forms)
        existing = ""
        if os.path.exists(specs_path):
            with open(specs_path) as f:
                existing = f.read()
        header = "# %s specs\n\n" % proj.get("name", pid)
        if not existing.strip():
            existing = header
        # Remove any existing spec with same tid OR same feature base (canonical dedup)
        pattern_tid = re.compile(r"(?ms)^## (?:Spec: .+ \(%s\)|%s - .*?)(?=^## |\Z)" % (re.escape(tid), re.escape(tid)))
        existing = pattern_tid.sub("", existing)
        # also dedup by feature base: find headings whose base == new base
        def find_base_of_heading(h):
            m = re.match(r"## Spec:\s*(.+?)\s*\(" + TICKET_ID + r"\)", h)
            raw = m.group(1).strip() if m else h
            return spec_base(raw)
        # remove sections whose heading base matches new base
        parts = re.split(r"(?m)(?=^## )", existing)
        kept = []
        for p in parts:
            hm = re.match(r"(?m)^## Spec:\s*(.+?)\s*\(" + TICKET_ID + r"\)", p)
            if hm and spec_base(hm.group(1).strip()) == base:
                continue
            kept.append(p)
        existing = "".join(kept)
        # keep onboarding guide intact: insert before marker if present
        marker = "<!-- sync entries below"
        if marker in existing:
            existing = existing.replace(marker, section + "\n" + marker)
        else:
            existing = existing.rstrip() + "\n\n" + section + "\n"
        tmp = specs_path + ".tmp"
        with open(tmp, "w") as f:
            f.write(existing)
        os.replace(tmp, specs_path)
        # archive card
        self.set_field_line(path, "Archived", "yes")
        try:
            resync_board(d)
        except RuntimeError as ex:
            return send_json(self, 500, {"error": str(ex)})
        return send_json(self, 200, {"id": tid, "project": pid, "specs": specs_path, "archived": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("kanban-monitor on :%d (root %s)" % (port, ROOT), flush=True)
    srv.serve_forever()
