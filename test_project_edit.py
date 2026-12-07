import json, os, tempfile, shutil, unittest, importlib.util, threading, http.client
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec); spec.loader.exec_module(server)

class FakeHandler(server.Handler):
    def log_message(self, *a): pass

class TestProjectEdit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old_projects = server.PROJECTS_FILE
        server.PROJECTS_FILE = os.path.join(self.tmp, "projects.json")
        self._seed()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
        self.port = self.httpd.server_port
        self.t = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.t.start()

    def tearDown(self):
        self.httpd.shutdown(); self.httpd.server_close()
        server.PROJECTS_FILE = self.old_projects
        shutil.rmtree(self.tmp)

    def _seed(self):
        with open(server.PROJECTS_FILE, "w") as f:
            json.dump({"updated": "2026-01-01T00:00:00+00:00", "projects": [
                {"id": "alpha", "name": "Alpha", "description": "first", "directory": "/projects/alpha"},
                {"id": "beta", "name": "Beta", "description": "second", "directory": "/projects/beta"},
            ]}, f)

    def _store(self):
        with open(server.PROJECTS_FILE) as f:
            return json.load(f)

    def patch(self, path, body=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        data = raw if raw is not None else json.dumps(body)
        conn.request("PATCH", path, body=data, headers={"Content-Type": "application/json"})
        r = conn.getresponse(); text = r.read().decode(); conn.close()
        return r.status, json.loads(text)

    def test_patch_name_and_description_persists(self):
        st, body = self.patch("/api/projects/alpha", {"name": "  Alpha 2  ", "description": " changed "})
        self.assertEqual(st, 200)
        self.assertEqual(body["name"], "Alpha 2")
        self.assertEqual(body["description"], "changed")
        store = self._store()
        entry = next(p for p in store["projects"] if p["id"] == "alpha")
        self.assertEqual(entry["name"], "Alpha 2")
        self.assertEqual(entry["description"], "changed")
        self.assertEqual(entry["directory"], "/projects/alpha")
        self.assertNotEqual(store["updated"], "2026-01-01T00:00:00+00:00")

    def test_empty_name_rejected_and_file_unchanged(self):
        before = self._store()
        st, body = self.patch("/api/projects/alpha", {"name": "   ", "description": "x"})
        self.assertEqual(st, 400)
        self.assertEqual(body["error"], "name is required")
        self.assertEqual(self._store(), before)

    def test_invalid_id_rejected(self):
        st, body = self.patch("/api/projects/.", {"name": "x"})
        self.assertEqual(st, 400)
        self.assertEqual(body["error"], "invalid project id")

    def test_unknown_id_404(self):
        st, body = self.patch("/api/projects/nope", {"name": "x"})
        self.assertEqual(st, 404)
        self.assertIn("nope", body["error"])

    def test_malformed_json_rejected(self):
        before = self._store()
        st, body = self.patch("/api/projects/alpha", raw="{not json")
        self.assertEqual(st, 400)
        self.assertEqual(body["error"], "invalid JSON")
        self.assertEqual(self._store(), before)

    def test_non_object_body_rejected(self):
        st, body = self.patch("/api/projects/alpha", ["name", "x"])
        self.assertEqual(st, 400)
        self.assertEqual(body["error"], "invalid JSON body")

    def test_immutable_fields_ignored(self):
        st, body = self.patch("/api/projects/alpha", {"name": "Renamed", "id": "other", "directory": "/tmp"})
        self.assertEqual(st, 200)
        self.assertEqual(body["id"], "alpha")
        self.assertEqual(body["directory"], "/projects/alpha")
        entry = next(p for p in self._store()["projects"] if p["id"] == "alpha")
        self.assertEqual(entry["id"], "alpha")
        self.assertEqual(entry["directory"], "/projects/alpha")

    def test_other_projects_untouched(self):
        self.patch("/api/projects/alpha", {"name": "Renamed"})
        beta = next(p for p in self._store()["projects"] if p["id"] == "beta")
        self.assertEqual(beta, {"id": "beta", "name": "Beta", "description": "second", "directory": "/projects/beta"})

if __name__ == "__main__":
    unittest.main()
