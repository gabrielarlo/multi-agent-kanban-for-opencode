import http.client
import importlib.util
import json
import os
import shutil
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class FakeHandler(server.Handler):
    def log_message(self, *a):
        pass


class TestProjectTraversal(unittest.TestCase):
    def setUp(self):
        self.assertEqual(server.HOST_PREFIX, "/Volumes/PANDORA/PROJECTS")
        self.tmp = tempfile.mkdtemp()
        self.saved = {k: getattr(server, k) for k in ("PROJECTS_FILE", "PROJECTS_ROOT")}
        server.PROJECTS_FILE = os.path.join(self.tmp, "projects.json")
        server.PROJECTS_ROOT = os.path.join(self.tmp, "projects")
        os.makedirs(server.PROJECTS_ROOT, exist_ok=True)
        with open(server.PROJECTS_FILE, "w") as f:
            json.dump({"updated": "2026-01-01T00:00:00+00:00", "projects": []}, f)
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
        self.port = self.httpd.server_port
        self.t = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.t.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        for k, v in self.saved.items():
            setattr(server, k, v)
        shutil.rmtree(self.tmp)

    def _request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        data = json.dumps(body) if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        conn.request(method, path, body=data, headers=headers)
        r = conn.getresponse()
        text = r.read().decode()
        conn.close()
        return r.status, (json.loads(text) if text else None)

    def _store(self):
        with open(server.PROJECTS_FILE) as f:
            return json.load(f)

    # AC1: traversal rejected
    def test_traversal_dotdot_returns_400(self):
        st, _ = self._request(
            "POST", "/api/projects",
            {"directory": "/Volumes/PANDORA/PROJECTS/a/../escape-target"})
        self.assertEqual(st, 400)

    def test_traversal_error_mentions_escapes_or_safe_name(self):
        st, body = self._request(
            "POST", "/api/projects",
            {"directory": "/Volumes/PANDORA/PROJECTS/a/../escape-target"})
        self.assertEqual(st, 400)
        self.assertIn("error", body)
        self.assertRegex(body["error"], r"(?i)escape|safe name")

    def test_traversal_projects_json_unchanged(self):
        before = self._store()
        self._request("POST", "/api/projects",
                      {"directory": "/Volumes/PANDORA/PROJECTS/a/../escape-target"})
        self.assertEqual(self._store(), before)

    def test_traversal_creates_nothing_on_disk(self):
        before = set(os.listdir(server.PROJECTS_ROOT))
        self._request("POST", "/api/projects",
                      {"directory": "/Volumes/PANDORA/PROJECTS/a/../escape-target"})
        self.assertEqual(set(os.listdir(server.PROJECTS_ROOT)), before)
        self.assertFalse(os.path.exists(os.path.join(server.PROJECTS_ROOT, "escape-target")))

    # AC2: legit host-prefix project accepted and seeded
    def test_legit_host_prefix_returns_201(self):
        st, body = self._request(
            "POST", "/api/projects",
            {"directory": "/Volumes/PANDORA/PROJECTS/legit-proj"})
        self.assertEqual(st, 201)
        self.assertEqual(body["id"], "legit-proj")

    def test_legit_seeds_board_json(self):
        st, _ = self._request(
            "POST", "/api/projects",
            {"directory": "/Volumes/PANDORA/PROJECTS/legit-proj"})
        self.assertEqual(st, 201)
        board_path = os.path.join(server.PROJECTS_ROOT, "legit-proj", "kanban", "board.json")
        self.assertTrue(os.path.isfile(board_path))
        with open(board_path) as f:
            board = json.load(f)
        self.assertIn("columns", board)
        self.assertIn("agents", board)

    def test_legit_registered_in_projects_json(self):
        self._request("POST", "/api/projects",
                      {"directory": "/Volumes/PANDORA/PROJECTS/legit-proj"})
        ids = [p["id"] for p in self._store()["projects"]]
        self.assertIn("legit-proj", ids)


if __name__ == "__main__":
    unittest.main()
