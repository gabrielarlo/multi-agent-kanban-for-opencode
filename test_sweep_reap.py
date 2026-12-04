"""Reap pass: dead 'working' badges clear, live runs are untouched."""
import importlib.util
import json
import os
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "rks", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "scripts", "run-kanban-sweep.py"))
rks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rks)


def seed_board(kdir, agents):
    board = {"updated": "t", "columns": [], "maxAutoRounds": 12,
             "tasks": [], "agents": agents}
    with open(os.path.join(kdir, "board.json"), "w") as f:
        json.dump(board, f)


def working_row(agent):
    return {"id": agent, "name": agent, "status": "working",
            "task": "T-000001", "lastAction": "Picked up T-000001"}


class TestReapStaleAgents(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="reap-")
        self.kdir = os.path.join(self.tmp, "kanban")
        os.makedirs(self.kdir)
        # Point lock template at the tmp dir via cwd-independent names is
        # invasive; instead use a fake pid whose lock dirs do not exist.
        self.pid = "reaptest-%d" % os.getpid()

    def read_agents(self):
        with open(os.path.join(self.kdir, "board.json")) as f:
            return json.load(f)["agents"]

    def test_dead_badge_cleared(self):
        seed_board(self.kdir, [working_row("kanban-editor")])
        rks.reap_stale_agents([(self.pid, self.kdir)])
        (a,) = self.read_agents()
        self.assertEqual(a["status"], "idle")
        self.assertIsNone(a["task"])

    def test_live_run_untouched(self):
        seed_board(self.kdir, [working_row("kanban-reviewer")])
        self.assertTrue(rks.acquire_agent_lock(self.pid, "kanban-reviewer"))
        try:
            rks.reap_stale_agents([(self.pid, self.kdir)])
            (a,) = self.read_agents()
            self.assertEqual(a["status"], "working")
            self.assertEqual(a["task"], "T-000001")
        finally:
            rks.release_agent_lock(self.pid, "kanban-reviewer")


if __name__ == "__main__":
    unittest.main()
