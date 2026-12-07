"""Configurable ticket ID prefix: settings, next id, blocked-by, prune, spec sync."""
import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

from server import (Handler, load_board_settings, save_board_settings,
                    next_task_id, normalize_ticket_prefix, prune_synced)


def write_card(d, name, text):
    path = os.path.join(d, name)
    with open(path, "w") as f:
        f.write(text)
    return path


class TestPrefixSettings(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_default_prefix_is_T(self):
        self.assertEqual(load_board_settings(self.tmp)["ticketPrefix"], "T")

    def test_prefix_only_save_preserves_retention(self):
        save_board_settings(self.tmp, days=30)
        save_board_settings(self.tmp, ticketPrefix="bug")
        s = load_board_settings(self.tmp)
        self.assertEqual(s["syncedRetentionDays"], 30)
        self.assertEqual(s["ticketPrefix"], "BUG")

    def test_invalid_prefix_rejected(self):
        for bad in ("", "1BAD", "A" * 17, "BAD-PREFIX"):
            with self.assertRaises(ValueError):
                normalize_ticket_prefix(bad)

    def test_next_id_per_prefix_sequence(self):
        d = self.tmp
        write_card(d, "T-000100-old.md", "# T-000100 - old\n\n- State: Backlog\n")
        save_board_settings(d, ticketPrefix="CAN")
        # New prefix starts its own sequence at 0 even though T ids exist.
        self.assertEqual(next_task_id(d), "CAN-000000")
        write_card(d, "CAN-000000-first.md", "# CAN-000000 - first\n\n- State: Backlog\n")
        self.assertEqual(next_task_id(d), "CAN-000001")
        save_board_settings(d, ticketPrefix="T")
        self.assertEqual(next_task_id(d), "T-000101")

    def test_next_id_ignores_other_prefixes(self):
        d = self.tmp
        write_card(d, "T-000136-high.md", "# T-000136 - high\n\n- State: Done\n")
        with open(os.path.join(d, "DONE.md"), "w") as f:
            f.write("- T-000140 - gone - done 2026-12-06\n")
        save_board_settings(d, ticketPrefix="KAN")
        self.assertEqual(next_task_id(d), "KAN-000000")

    def test_blocked_by_accepts_configured_prefix(self):
        d = self.tmp
        write_card(d, "BUG-000001-x.md", "# BUG-000001 - x\n\n- State: Backlog\n")
        self.assertEqual(Handler.normalize_blocked_by("bug-1", d), "BUG-000001")
        with self.assertRaises(ValueError):
            Handler.normalize_blocked_by("BUG-1", d, self_tid="BUG-000001")

    def test_prune_deletes_synced_configured_prefix_card(self):
        d = os.path.join(self.tmp, "kanban")
        os.makedirs(d)
        save_board_settings(d, days=90)
        with open(os.path.join(self.tmp, "specs.md"), "w") as f:
            f.write("## Spec: Old bug (BUG-000001)\n")
        write_card(d, "BUG-000001-old.md",
                   "# BUG-000001 - Old bug\n\n- State: Done\n- Archived: yes\n"
                   "- Done at: 2020-01-01T00:00:00+00:00\n- Goal: old\n")
        keep = write_card(d, "BUG-000002-new.md",
                          "# BUG-000002 - New bug\n\n- State: Backlog\n- Goal: new\n")
        import server
        old_resync = server.resync_board
        server.resync_board = lambda *a: None
        try:
            removed = prune_synced(d)
        finally:
            server.resync_board = old_resync
        self.assertEqual(removed, ["BUG-000001"])
        self.assertFalse(os.path.exists(os.path.join(d, "BUG-000001-old.md")))
        self.assertTrue(os.path.exists(keep))


class TestSpecSyncDedup(unittest.TestCase):
    """The spec upsert path recognises configured-prefix headings."""

    def setUp(self):
        import server as srv
        self.srv = srv
        self.tmp = tempfile.mkdtemp()
        self.kanban = os.path.join(self.tmp, "kanban")
        os.makedirs(self.kanban)
        self.old = (srv.KANBAN_DIR, srv.PROJECTS_FILE, srv.resync_board)
        srv.KANBAN_DIR = self.kanban
        srv.PROJECTS_FILE = os.path.join(self.tmp, "projects.json")
        srv.resync_board = lambda *a: None
        with open(srv.PROJECTS_FILE, "w") as f:
            json.dump({"projects": [{"id": "p", "name": "P", "directory": self.tmp}]}, f)
        with open(os.path.join(self.tmp, "specs.md"), "w") as f:
            f.write("# P specs\n\n## Spec: Toaster (BUG-000001)\n- Intent: old\n")
        self.card = os.path.join(self.kanban, "BUG-000002-toaster.md")
        with open(self.card, "w") as f:
            f.write("# BUG-000002 - Toaster: new behaviour\n\n- State: Done\n"
                    "- Type: FEAT\n- Goal: new toaster\n- Acceptance criteria:\n"
                    "  - [ ] second\n")
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.port = self.httpd.server_port
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def _handler(self):
        class H(self.srv.Handler):
            def log_message(self, *a):
                pass
        return H

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        (self.srv.KANBAN_DIR, self.srv.PROJECTS_FILE,
         self.srv.resync_board) = self.old
        shutil.rmtree(self.tmp)

    def test_sync_leaves_one_section(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        conn.request("POST", "/api/tasks/BUG-000002/sync", body="{}",
                     headers={"Content-Type": "application/json"})
        r = conn.getresponse()
        body = json.loads(r.read().decode())
        conn.close()
        self.assertEqual(r.status, 200, body)
        with open(os.path.join(self.tmp, "specs.md")) as f:
            specs = f.read()
        self.assertEqual(specs.count("## Spec: Toaster"), 1)
        self.assertIn("(BUG-000002)", specs)
        self.assertNotIn("(BUG-000001)", specs)


if __name__ == "__main__":
    unittest.main()
