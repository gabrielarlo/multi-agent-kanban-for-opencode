import json, os, tempfile, shutil, unittest, importlib.util, threading, http.client
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("server", os.path.join(ROOT, "server.py"))
server = importlib.util.module_from_spec(spec); spec.loader.exec_module(server)

sweep_spec = importlib.util.spec_from_file_location(
    "kanban_sweep", os.path.join(ROOT, "scripts", "run-kanban-sweep.py"))
sweep = importlib.util.module_from_spec(sweep_spec); sweep_spec.loader.exec_module(sweep)


class FakeHandler(server.Handler):
    def log_message(self, *a): pass


class TestProjectModel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = {k: getattr(server, k) for k in
                      ("PROJECTS_FILE", "MODELS_FILE", "KANBAN_DIR", "PROJECTS_ROOT")}
        self.saved_fetch = server.fetch_opencode_models
        self.saved_cache = dict(server._MODEL_CACHE)
        server.PROJECTS_FILE = os.path.join(self.tmp, "projects.json")
        server.MODELS_FILE = os.path.join(self.tmp, "models.json")
        server.KANBAN_DIR = os.path.join(self.tmp, "local-kanban")
        server.PROJECTS_ROOT = os.path.join(self.tmp, "projects")
        os.makedirs(server.KANBAN_DIR, exist_ok=True)
        os.makedirs(server.PROJECTS_ROOT, exist_ok=True)
        self.models = ["model-a", "model-b", "model-c"]
        server.fetch_opencode_models = lambda: list(self.models)
        server._MODEL_CACHE.clear(); server._MODEL_CACHE.update({"at": 0.0, "items": []})
        with open(server.MODELS_FILE, "w") as f:
            json.dump({"defaults": self.models, "selected": "model-a"}, f)
        self._seed()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
        self.port = self.httpd.server_port
        self.t = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.t.start()

    def tearDown(self):
        self.httpd.shutdown(); self.httpd.server_close()
        for k, v in self.saved.items():
            setattr(server, k, v)
        server.fetch_opencode_models = self.saved_fetch
        server._MODEL_CACHE.clear(); server._MODEL_CACHE.update(self.saved_cache)
        shutil.rmtree(self.tmp)

    def _seed(self):
        projects = []
        for pid in ("alpha", "beta", "gamma"):
            d = os.path.join(server.PROJECTS_ROOT, pid)
            os.makedirs(d, exist_ok=True)
            projects.append({"id": pid, "name": pid.title(), "directory": d})
        with open(server.PROJECTS_FILE, "w") as f:
            json.dump({"updated": "2026-01-01T00:00:00+00:00", "projects": projects}, f)

    def _request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port)
        data = json.dumps(body) if body is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        conn.request(method, path, body=data, headers=headers)
        r = conn.getresponse(); text = r.read().decode(); conn.close()
        return r.status, (json.loads(text) if text else None)

    def _models_bytes(self):
        with open(server.MODELS_FILE, "rb") as f:
            return f.read()

    def _select(self, pid, model):
        return self._request("POST", "/api/models?project=" + pid, {"selected": model})

    def _settings(self, pid):
        st, body = self._request("GET", "/api/settings?project=" + pid)
        self.assertEqual(st, 200)
        return body

    def test_selection_is_isolated_per_project(self):
        self.assertEqual(self._select("alpha", "model-b")[0], 200)
        self.assertEqual(self._select("beta", "model-c")[0], 200)
        self.assertEqual(self._settings("alpha")["selectedModel"], "model-b")
        self.assertEqual(self._settings("beta")["selectedModel"], "model-c")
        # beta's write did not change alpha
        self.assertEqual(self._settings("alpha")["selectedModel"], "model-b")

    def test_unselected_project_keeps_global_fallback(self):
        self._select("alpha", "model-c")
        self.assertEqual(self._settings("gamma")["selectedModel"], "")
        st, body = self._request("GET", "/api/models")
        self.assertEqual(st, 200)
        self.assertEqual(body["selected"], "model-a")

    def test_post_never_writes_models_json(self):
        before = self._models_bytes()
        self._select("alpha", "model-c")
        self._select("beta", "model-b")
        self.assertEqual(self._models_bytes(), before)

    def test_unknown_model_rejected(self):
        st, body = self._select("alpha", "nope")
        self.assertEqual(st, 400)
        self.assertIn("nope", body["error"])
        self.assertEqual(self._settings("alpha")["selectedModel"], "")

    def test_invalid_project_id_rejected(self):
        st, body = self._request("POST", "/api/models?project=.", {"selected": "model-a"})
        self.assertEqual(st, 400)

    def test_unknown_project_404(self):
        st, body = self._request("POST", "/api/models?project=nope", {"selected": "model-a"})
        self.assertEqual(st, 404)

    def test_favorite_models_persist_per_project(self):
        st, body = self._request("POST", "/api/settings?project=alpha",
                                 {"favoriteModels": ["model-b", "model-c"]})
        self.assertEqual(st, 200)
        self.assertEqual(body["favoriteModels"], ["model-b", "model-c"])
        # multiple favorites survive a reload (GET reads from disk)
        self.assertEqual(self._settings("alpha")["favoriteModels"], ["model-b", "model-c"])
        # other projects are untouched
        self.assertEqual(self._settings("beta")["favoriteModels"], [])

    def test_favorite_models_toggle_off(self):
        self._request("POST", "/api/settings?project=alpha",
                      {"favoriteModels": ["model-a", "model-b"]})
        self._request("POST", "/api/settings?project=alpha", {"favoriteModels": ["model-b"]})
        self.assertEqual(self._settings("alpha")["favoriteModels"], ["model-b"])

    def test_favorite_models_saved_without_touching_selection(self):
        self._select("alpha", "model-c")
        self._request("POST", "/api/settings?project=alpha", {"favoriteModels": ["model-a"]})
        settings = self._settings("alpha")
        self.assertEqual(settings["selectedModel"], "model-c")
        self.assertEqual(settings["favoriteModels"], ["model-a"])

    def test_favorite_models_normalized_and_invalid_rejected(self):
        st, body = self._request("POST", "/api/settings?project=alpha",
                                 {"favoriteModels": [" model-a ", "model-a", 3, ""]})
        self.assertEqual(st, 200)
        self.assertEqual(body["favoriteModels"], ["model-a"])
        st, _ = self._request("POST", "/api/settings?project=alpha", {"favoriteModels": "model-a"})
        self.assertEqual(st, 400)
        self.assertEqual(self._settings("alpha")["favoriteModels"], ["model-a"])

    def test_sweep_selected_model_prefers_project_then_global(self):
        saved_root = sweep.ROOT
        try:
            sweep.ROOT = self.tmp
            kdir = os.path.join(self.tmp, "sweep-board")
            os.makedirs(kdir, exist_ok=True)
            # fallback to global models.json
            self.assertEqual(sweep.selected_model(kdir), "model-a")
            # project settings win
            with open(os.path.join(kdir, "settings.json"), "w") as f:
                json.dump({"selectedModel": "model-c"}, f)
            self.assertEqual(sweep.selected_model(kdir), "model-c")
            # empty selection falls back again
            with open(os.path.join(kdir, "settings.json"), "w") as f:
                json.dump({"selectedModel": ""}, f)
            self.assertEqual(sweep.selected_model(kdir), "model-a")
        finally:
            sweep.ROOT = saved_root


if __name__ == "__main__":
    unittest.main()
