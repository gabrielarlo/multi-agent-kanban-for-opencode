"""Tickets domain: delete/archive tickets and FTS5 task search."""


import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


def check_deletable(state, confirm=True, archived=False):
    if state == "Done" and not archived:
        raise ValueError("cannot delete a Done ticket")
    if not confirm:
        raise ValueError("confirmation required")


def check_archivable(state, confirm=True):
    if state != "Done":
        raise ValueError("only Done tickets can be archived")
    if not confirm:
        raise ValueError("confirmation required")


@dataclass
class Ticket:
    id: int
    title: str
    state: str
    archived: bool = False
    archived_at: Optional[str] = None
    goal: str = ""
    body: str = ""


class TicketStore:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            "CREATE TABLE tickets (id INTEGER PRIMARY KEY, title TEXT, state TEXT, "
            "archived INTEGER DEFAULT 0, archived_at TEXT, goal TEXT DEFAULT '', body TEXT DEFAULT '')"
        )
        self.conn.execute(
            "CREATE VIRTUAL TABLE tickets_fts USING fts5("
            "task_id UNINDEXED, tid, title, goal, body, state UNINDEXED)"
        )
        self.conn.commit()

    @staticmethod
    def _tid_variants(tid):
        tid = str(tid or "").strip()
        if not tid:
            return ""
        # FTS5 splits on hyphens, so store spaced/joined variants too.
        nospace = re.sub(r"[\s-]+", "", tid)
        spaced = re.sub(r"[\s-]+", " ", tid)
        parts = [tid, spaced, nospace]
        return " ".join(dict.fromkeys(p for p in parts if p))

    def add_ticket(self, ticket_id, title, state="Backlog", goal="", body=""):
        self.conn.execute(
            "INSERT INTO tickets (id, title, state, goal, body) VALUES (?, ?, ?, ?, ?)",
            (ticket_id, title, state, goal, body),
        )
        self.conn.execute(
            "INSERT INTO tickets_fts(task_id, tid, title, goal, body, state) VALUES (?, ?, ?, ?, ?, ?)",
            (str(ticket_id), self._tid_variants(ticket_id), title, goal, body, state),
        )
        self.conn.commit()

    def get_ticket(self, ticket_id):
        row = self.conn.execute(
            "SELECT id, title, state, archived, archived_at, goal, body FROM tickets WHERE id=?",
            (ticket_id,),
        ).fetchone()
        if not row:
            return None
        return Ticket(id=row[0], title=row[1], state=row[2],
                      archived=bool(row[3]), archived_at=row[4],
                      goal=row[5] or "", body=row[6] or "")

    def archive_ticket(self, ticket_id, confirm=False):
        row = self.conn.execute(
            "SELECT state, archived, archived_at FROM tickets WHERE id=?", (ticket_id,)
        ).fetchone()
        if row is None:
            raise ValueError("ticket not found")
        check_archivable(row[0], confirm)
        if row[1]:
            return  # idempotent: re-archive is a no-op
        self.conn.execute(
            "UPDATE tickets SET archived=1, archived_at=? WHERE id=?",
            (datetime.now(timezone.utc).isoformat(), ticket_id),
        )
        self.conn.commit()

    def delete_ticket(self, ticket_id, confirm=False):
        row = self.conn.execute(
            "SELECT state FROM tickets WHERE id=?", (ticket_id,)
        ).fetchone()
        if row is None:
            raise ValueError("ticket not found")
        check_deletable(row[0], confirm)
        self.conn.execute("DELETE FROM tickets_fts WHERE task_id=?", (str(ticket_id),))
        self.conn.execute("DELETE FROM tickets WHERE id=?", (ticket_id,))
        self.conn.commit()

    _TEXT_FIELDS = ("title", "goal", "plan", "verdict", "review",
                      "implNotes", "steer", "done", "type", "ownerChain")

    @staticmethod
    def _card_text(c):
        """All searchable ticket text: id variants plus every content field."""
        parts = []
        for key in TicketStore._TEXT_FIELDS:
            v = c.get(key, "")
            if v:
                parts.append(str(v))
        for key in ("ac", "questions", "timeline", "steerHistory"):
            v = c.get(key, [])
            if isinstance(v, list):
                parts.extend(str(a.get("text", "") if isinstance(a, dict) else a) for a in v if a)
            elif v:
                parts.append(str(v))
        extra = str(c.get("body", "") or "")
        if extra:
            parts.append(extra)
        return " ".join(parts)

    def index_cards(self, cards):
        """Rebuild FTS index from task card dicts (id, title, goal, body/ac, state)."""
        self.conn.execute("DELETE FROM tickets_fts")
        for c in cards:
            tid = str(c.get("id", ""))
            title = str(c.get("title", "") or "")
            goal = str(c.get("goal", "") or "")
            body = self._card_text(c)
            state = str(c.get("state", "") or "")
            self.conn.execute(
                "INSERT INTO tickets_fts(task_id, tid, title, goal, body, state) VALUES (?, ?, ?, ?, ?, ?)",
                (tid, self._tid_variants(tid), title, goal, body, state),
            )
        self.conn.commit()

    @staticmethod
    def _fts_query(query):
        # Quote tokens so user input is treated as literals, not FTS syntax.
        # Drop single-char tokens (e.g. the "T" in "T-000113"): the fast
        # path covers id lookup, and a lone prefix only adds noise.
        tokens = [t for t in re.findall(r"[A-Za-z0-9_]+", query or "") if len(t) > 1]
        if not tokens:
            tokens = re.findall(r"[A-Za-z0-9_]+", query or "")
        if not tokens:
            return None
        return " ".join('"' + t.replace('"', '""') + '"' for t in tokens)

    def search(self, query, limit=20):
        """Search indexed tasks via FTS5 MATCH. Returns list of dicts."""
        q = (query or "").strip()
        if not q:
            return []
        seen = set()
        out = []
        # Fast path: ticket-id prefix (handles hyphens FTS splits on).
        m = re.search(r"[A-Za-z][A-Za-z0-9]*-?\d{1,8}", q)
        if m:
            digits = re.sub(r"\D", "", m.group(0))
            first = q.lower().split()[0].lower()
            prefix_rows = []
            for row in self.conn.execute("SELECT task_id, title, goal, state FROM tickets_fts").fetchall():
                rid = str(row[0] or "")
                rdigits = re.sub(r"\D", "", rid)
                if (rdigits.startswith(digits) or rdigits.endswith(digits)
                        or rid.lower() == first):
                    if rid not in seen:
                        seen.add(rid)
                        prefix_rows.append({"id": rid, "title": row[1], "goal": row[2], "state": row[3], "score": -10.0})
            out.extend(prefix_rows[:limit])
            if len(out) >= limit:
                return out
        match = self._fts_query(q)
        if not match:
            return out
        rows = self.conn.execute(
            "SELECT task_id, title, goal, body, state, bm25(tickets_fts) AS score "
            "FROM tickets_fts WHERE tickets_fts MATCH ? ORDER BY score LIMIT ?",
            (match, limit),
        ).fetchall()
        for r in rows:
            if r[0] in seen:
                continue
            seen.add(r[0])
            out.append(
                {
                    "id": r[0],
                    "title": r[1],
                    "goal": r[2],
                    "state": r[4],
                    "score": r[5],
                }
            )
            if len(out) >= limit:
                break
        return out


default_store = TicketStore()


def delete_ticket(ticket_id, confirm=False, store=None):
    s = store if store is not None else default_store
    return s.delete_ticket(ticket_id, confirm=confirm)


def archive_ticket(ticket_id, confirm=False, store=None):
    s = store if store is not None else default_store
    return s.archive_ticket(ticket_id, confirm=confirm)