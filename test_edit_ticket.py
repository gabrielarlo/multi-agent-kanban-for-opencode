import json, os, tempfile, shutil, unittest, importlib.util, threading, http.client
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec); spec.loader.exec_module(server)

class FakeHandler(server.Handler):
    def log_message(self, *a): pass

class TestEditTicket(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old_tasks = server.KANBAN_DIR
        self.old_sync = server.SYNC_BOARD
        self.old_root = server.ROOT
        self.old_resync = server.resync_board
        server.KANBAN_DIR = os.path.join(self.tmp, "kanban")
        os.makedirs(server.KANBAN_DIR, exist_ok=True)
        server.SYNC_BOARD = os.path.join(ROOT, "scripts", "sync-board.py")
        server.ROOT = ROOT
        server.resync_board = lambda *a: None
        self.card = os.path.join(server.KANBAN_DIR, "T-000001-test.md")
        self._write(self.card, state="Backlog", title="Old title", goal="Old goal", ac=["old ac"])
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
        self.port = self.httpd.server_port
        self.t = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.t.start()

    def tearDown(self):
        self.httpd.shutdown(); self.httpd.server_close()
        server.KANBAN_DIR = self.old_tasks; server.SYNC_BOARD = self.old_sync
        server.ROOT = self.old_root; server.resync_board = self.old_resync
        shutil.rmtree(self.tmp)

    def _write(self, path, state="Backlog", title="Old title", goal="Old goal", ac=None):
        ac = ["TBD"] if ac is None else ac
        lines = [
            "# T-000001 - %s" % title, "",
            "- State: %s" % state, "- Type: FEAT", "- Trigger:", "- Hold:", "- Owner chain:",
            "- Planner runs: 1", "- Challenger runs: 2", "- Auto rounds: 3", "- Last: planner",
            "- Picked up at:", "- First challenged at:", "- Done at:",
            "- Picked up by:", "- First challenged by:",
            "- Updated at: 2026-01-01T00:00:00+00:00",
            "- Goal: %s" % goal,
            "- Acceptance criteria:",
        ] + ["  - [ ] %s" % a for a in ac] + [
            "- Plan: keep", "- Challenger verdict: approve", "- Implementation notes: none",
            "- Review findings: none", "- Done: ",
        ]
        with open(path, "w") as f:
            f.write("\n".join(lines) + "\n")

    def post(self, path, body):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        b = json.dumps(body)
        conn.request("POST", path, body=b, headers={"Content-Type": "application/json"})
        r = conn.getresponse(); data = r.read().decode(); conn.close()
        return r.status, json.loads(data)

    def test_backlog_edit_persists(self):
        st, body = self.post("/api/tasks/T-000001/edit", {"title": "New title", "goal": "New goal", "ac": ["first", "second"]})
        self.assertEqual(st, 200)
        self.assertEqual(body["id"], "T-000001")
        with open(self.card) as f: c = f.read()
        self.assertIn("# T-000001 - New title", c)
        self.assertIn("- Goal: New goal", c)
        self.assertIn("  - [ ] first", c)
        self.assertIn("  - [ ] second", c)
        self.assertIn("- Planner runs: 1", c)
        self.assertIn("- Challenger verdict: approve", c)
        self.assertIn("- Plan: keep", c)

    def test_edit_preserves_existing_marks(self):
        with open(self.card) as f: c = f.read()
        with open(self.card, "w") as f: f.write(c.replace("  - [ ] old ac", "  - [x] old ac"))
        st, _ = self.post("/api/tasks/T-000001/edit", {"title": "New title", "goal": "G", "ac": ["old ac", "new ac"]})
        self.assertEqual(st, 200)
        with open(self.card) as f: c = f.read()
        self.assertIn("  - [x] old ac", c)
        self.assertIn("  - [ ] new ac", c)

    def test_empty_ac_normalizes_tbd(self):
        st, body = self.post("/api/tasks/T-000001/edit", {"title": "T", "goal": "G", "ac": []})
        self.assertEqual(st, 200)
        with open(self.card) as f: c = f.read()
        self.assertIn("  - [ ] TBD", c)

    def test_non_backlog_rejected(self):
        self._write(self.card, state="Planned")
        st, body = self.post("/api/tasks/T-000001/edit", {"title": "X", "goal": "G", "ac": ["a"]})
        self.assertEqual(st, 409)
        self.assertIn("Backlog", body["error"])

    def test_missing_title_rejected(self):
        st, body = self.post("/api/tasks/T-000001/edit", {"title": "  ", "goal": "G", "ac": ["a"]})
        self.assertEqual(st, 400)

    def test_missing_task_404(self):
        st, _ = self.post("/api/tasks/T-999999/edit", {"title": "X", "goal": "G", "ac": ["a"]})
        self.assertEqual(st, 404)

    def test_goal_only_create_succeeds(self):
        st, body = self.post("/api/tasks", {"title": "", "goal": "Ship auto fill title", "ac": []})
        self.assertEqual(st, 201)
        self.assertEqual(body["title"], "Untitled")
        self.assertTrue(body["id"].startswith("T-"))
        matches = [p for p in os.listdir(server.KANBAN_DIR) if p.startswith(body["id"]) and p.endswith(".md")]
        self.assertEqual(len(matches), 1)
        name = matches[0]
        self.assertIn("ship-auto-fill-title", name)
        with open(os.path.join(server.KANBAN_DIR, name)) as f: c = f.read()
        self.assertIn("# %s - Untitled" % body["id"], c)
        self.assertIn("- Goal: Ship auto fill title", c)
        self.assertIn("- State: Backlog", c)

    def test_create_rejects_empty_title_and_goal(self):
        st, body = self.post("/api/tasks", {"title": "  ", "goal": " ", "ac": []})
        self.assertEqual(st, 400)
        self.assertIn("title or goal", body["error"])

if __name__ == "__main__":
    unittest.main()
