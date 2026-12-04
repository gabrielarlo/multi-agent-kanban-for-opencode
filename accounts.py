"""Accounts domain: archive an account (admin only, cascades to contacts/invoices)."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Account:
    id: int
    name: str
    archived: bool = False
    archived_at: Optional[str] = None
    archived_by: Optional[int] = None


class AccountStore:
    def __init__(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute(
            "CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT, archived INTEGER DEFAULT 0, "
            "archived_at TEXT, archived_by INTEGER)"
        )
        self.conn.execute(
            "CREATE TABLE contacts (id INTEGER PRIMARY KEY, account_id INTEGER, archived INTEGER DEFAULT 0, "
            "archived_at TEXT, archived_by INTEGER)"
        )
        self.conn.execute(
            "CREATE TABLE invoices (id INTEGER PRIMARY KEY, account_id INTEGER, archived INTEGER DEFAULT 0, "
            "archived_at TEXT, archived_by INTEGER)"
        )
        self.conn.commit()

    def add_account(self, account_id, name):
        self.conn.execute("INSERT INTO accounts (id, name) VALUES (?, ?)", (account_id, name))
        self.conn.commit()

    def add_contact(self, contact_id, account_id):
        self.conn.execute("INSERT INTO contacts (id, account_id) VALUES (?, ?)", (contact_id, account_id))
        self.conn.commit()

    def add_invoice(self, invoice_id, account_id):
        self.conn.execute("INSERT INTO invoices (id, account_id) VALUES (?, ?)", (invoice_id, account_id))
        self.conn.commit()

    def archive_account(self, account_id, actor_role, actor_id):
        if actor_role != "admin":
            raise PermissionError("only admins can archive accounts")
        cur = self.conn.cursor()
        try:
            cur.execute("BEGIN")
            row = cur.execute(
                "SELECT archived FROM accounts WHERE id = ?", (account_id,)
            ).fetchone()
            if row is None:
                raise ValueError("account not found")
            if row[0]:
                self.conn.rollback()
                return
            now = datetime.now(timezone.utc).isoformat()
            cur.execute(
                "UPDATE accounts SET archived=1, archived_at=?, archived_by=? WHERE id=?",
                (now, actor_id, account_id),
            )
            cur.execute(
                "UPDATE contacts SET archived=1, archived_at=?, archived_by=? WHERE account_id=?",
                (now, actor_id, account_id),
            )
            cur.execute(
                "UPDATE invoices SET archived=1, archived_at=?, archived_by=? WHERE account_id=?",
                (now, actor_id, account_id),
            )
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def get_account(self, account_id):
        row = self.conn.execute(
            "SELECT id, name, archived, archived_at, archived_by FROM accounts WHERE id=?",
            (account_id,),
        ).fetchone()
        if not row:
            return None
        return Account(id=row[0], name=row[1], archived=bool(row[2]), archived_at=row[3], archived_by=row[4])

    def contacts_archived(self, account_id):
        rows = self.conn.execute(
            "SELECT archived FROM contacts WHERE account_id=?", (account_id,)
        ).fetchall()
        return all(bool(r[0]) for r in rows) if rows else True

    def invoices_archived(self, account_id):
        rows = self.conn.execute(
            "SELECT archived FROM invoices WHERE account_id=?", (account_id,)
        ).fetchall()
        return all(bool(r[0]) for r in rows) if rows else True


default_store = AccountStore()


def archive_account(account_id, actor_role, actor_id, store=None):
    s = store if store is not None else default_store
    return s.archive_account(account_id, actor_role, actor_id)