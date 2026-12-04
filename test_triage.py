import json, os, tempfile, shutil, unittest, importlib.util

ROOT = os.path.dirname(os.path.abspath(__file__))

spec = importlib.util.spec_from_file_location("sync_board", os.path.join(ROOT, "scripts", "sync-board.py"))
sb = importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)

triage_spec = importlib.util.spec_from_file_location("triage", os.path.join(ROOT, "scripts", "triage.py"))
triage = importlib.util.module_from_spec(triage_spec); triage_spec.loader.exec_module(triage)


class TestParseType(unittest.TestCase):
    def test_parse_includes_type_empty_default(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "T-000001-x.md")
        with open(p, "w") as f:
            f.write("# T-000001 - X\n\n- State: Backlog\n- Goal: g\n- Acceptance criteria:\n  - [ ] a\n")
        t = sb.parse(p)
        self.assertIn("type", t)
        self.assertEqual(t["type"], "")
        shutil.rmtree(d)

    def test_parse_includes_type_value(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "T-000002-x.md")
        with open(p, "w") as f:
            f.write("# T-000002 - X\n\n- State: Backlog\n- Type: FEAT\n- Goal: g\n- Acceptance criteria:\n  - [ ] a\n")
        t = sb.parse(p)
        self.assertEqual(t["type"], "FEAT")
        shutil.rmtree(d)


class TestTriageGuards(unittest.TestCase):
    def _card(self, ttype=""):
        line = "- Type: %s" % ttype if ttype else "- Type:"
        return "# T-1 - X\n\n- State: Backlog\n%s\n- Goal: g\n" % line

    def test_no_retriage_when_already_typed(self):
        for t in ["FEAT", "BUG", "SPIKE"]:
            ok, reason = triage.can_triage(self._card(t), "kanban-planner")
            self.assertFalse(ok)
            self.assertEqual(reason, "already typed")

    def test_planner_only_can_set_type(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "T-1.md")
        with open(p, "w") as f:
            f.write(self._card(""))
        ok, reason = triage.apply_type(p, "FEAT", "kanban-planner")
        self.assertTrue(ok, reason)
        with open(p) as f:
            self.assertIn("- Type: FEAT", f.read())
        shutil.rmtree(d)

    def test_non_planner_paths_do_not_mutate_type(self):
        for agent in ["kanban-challenger", "kanban-editor", "kanban-reviewer", "sweep", ""]:
            d = tempfile.mkdtemp()
            p = os.path.join(d, "T-1.md")
            with open(p, "w") as f:
                f.write(self._card(""))
            ok, reason = triage.apply_type(p, "BUG", agent)
            self.assertFalse(ok)
            with open(p) as f:
                self.assertIn("- Type:", f.read())
                self.assertNotIn("- Type: BUG", f.read())
            shutil.rmtree(d)


class TestClassification(unittest.TestCase):
    def test_laya_first_high_confidence(self):
        calls = {"laya": 0, "jev": 0}
        def laya_decide(**kw):
            calls["laya"] += 1
            return {"answers": {"type": {"type": "choice", "choice": "FEAT", "confidence": 0.92}}}
        def jev_decide(**kw):
            calls["jev"] += 1
            return {"type": "choice", "choice": "BUG", "confidence": 0.99}
        ttype, ev = triage.classify("t", "g", ["a"], laya_decide, jev_decide)
        self.assertEqual(ttype, "FEAT")
        self.assertEqual(calls["laya"], 1)
        self.assertEqual(calls["jev"], 0)
        self.assertEqual(ev["chosen"]["source"], "laya")

    def test_jev_fallback_on_low_laya_confidence(self):
        def laya_decide(**kw):
            return {"answers": {"type": {"type": "choice", "choice": "FEAT", "confidence": 0.4}}}
        def jev_decide(**kw):
            return {"type": "choice", "choice": "BUG", "confidence": 0.8}
        ttype, ev = triage.classify("t", "g", ["a"], laya_decide, jev_decide)
        self.assertEqual(ttype, "BUG")
        self.assertEqual(ev["chosen"]["source"], "jev")

    def test_jev_fallback_on_laya_unavailable(self):
        def laya_decide(**kw):
            raise RuntimeError("laya down")
        def jev_decide(**kw):
            return {"type": "choice", "choice": "SPIKE", "confidence": 0.75}
        ttype, ev = triage.classify("t", "g", ["a"], laya_decide, jev_decide)
        self.assertEqual(ttype, "SPIKE")
        self.assertEqual(ev["chosen"]["source"], "jev")
        self.assertIn("error", ev["laya"])

    def test_below_threshold_returns_none(self):
        def laya_decide(**kw):
            return {"answers": {"type": {"type": "choice", "choice": "FEAT", "confidence": 0.5}}}
        def jev_decide(**kw):
            return {"type": "choice", "choice": "BUG", "confidence": 0.55}
        ttype, ev = triage.classify("t", "g", ["a"], laya_decide, jev_decide)
        self.assertIsNone(ttype)
        self.assertTrue(ev["chosen"]["below_threshold"])

    def test_higher_confidence_wins_after_fallback(self):
        def laya_decide(**kw):
            return {"answers": {"type": {"type": "choice", "choice": "FEAT", "confidence": 0.59}}}
        def jev_decide(**kw):
            return {"type": "choice", "choice": "BUG", "confidence": 0.61}
        ttype, ev = triage.classify("t", "g", ["a"], laya_decide, jev_decide)
        self.assertEqual(ttype, "BUG")
        self.assertEqual(ev["chosen"]["source"], "jev")


if __name__ == "__main__":
    unittest.main()
