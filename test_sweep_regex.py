import importlib.util
import os
import unittest

_SPEC = importlib.util.spec_from_file_location(
    "run_kanban_sweep",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "scripts", "run-kanban-sweep.py"))
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


def write_card(d, tid, body):
    path = os.path.join(d, "%s-card.md" % tid)
    with open(path, "w") as f:
        f.write(body)
    return path


def read(path):
    with open(path) as f:
        return f.read()


class TestSweepRegexSafety(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp()

    def test_agent_error_with_backslash_u_does_not_raise(self):
        # Regression: raw agent stderr containing a "\u..." escape used to
        # kill the sweep tick with re.PatternError (repl mis-escape).
        path = write_card(self.tmp, "T-1",
                          "# T-1 - x\n\n- State: Backlog\n- Plan: (filled by Planner)\n")
        msg = 'timeout after 600s: {"oops": "\\u0041"} C:\\tmp\\x'
        _MOD.set_agent_error(path, "kanban-planner", "timeout", msg,
                             "2026-12-05T00:00:00+00:00", False, None)
        self.assertIn("- Agent error:", read(path))
        self.assertIn("\\u0041", read(path))

    def test_agent_error_replaces_existing_line(self):
        path = write_card(self.tmp, "T-2",
                          "# T-2 - x\n\n- State: Backlog\n- Agent error: old\n- Plan: p\n")
        _MOD.set_agent_error(path, "kanban-editor", "exit 1", "boom \\q",
                             "2026-12-05T00:00:00+00:00", False, None)
        text = read(path)
        self.assertEqual(text.count("- Agent error:"), 1)
        self.assertIn("boom \\\\q", text)  # json-escaped, content preserved

    def test_set_field_value_with_backslashes(self):
        path = write_card(self.tmp, "T-3",
                          "# T-3 - x\n\n- State: Backlog\n- Steer: old\n")
        _MOD.set_field(path, "Steer", "fix C:\\new\\tmp \\u1234 now")
        self.assertIn("- Steer: fix C:\\new\\tmp \\u1234 now", read(path))

    def test_planner_fallback_with_backslash_goal(self):
        path = write_card(self.tmp, "T-4",
                          "# T-4 - Untitled\n\n- State: Backlog\n"
                          "- Goal: handle C:\\tmp\\u0041 paths\n"
                          "- Acceptance criteria:\n  - [ ] TBD\n"
                          "- Plan: (filled by Planner)\n")
        _MOD.ensure_planner_output(path, "T-4")
        self.assertIn("C:\\tmp\\u0041", read(path))


if __name__ == "__main__":
    unittest.main()
