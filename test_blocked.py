import os
import tempfile
import unittest

from server import Handler


def write_card(d, tid, state="Backlog", blocked_by=""):
    path = os.path.join(d, "%s-some-task.md" % tid)
    with open(path, "w") as f:
        f.write("# %s - Some task\n\n- State: %s\n" % (tid, state))
        if blocked_by:
            f.write("- Blocked by: %s\n" % blocked_by)
    return path


class TestPendingBlockers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_no_blockers_is_empty(self):
        p = write_card(self.tmp, "T-000001")
        self.assertEqual(Handler._pending_blockers(self.tmp, p), [])

    def test_blocker_not_done_is_pending(self):
        write_card(self.tmp, "T-000002", state="Planned")
        p = write_card(self.tmp, "T-000001", blocked_by="T-000002")
        self.assertEqual(Handler._pending_blockers(self.tmp, p), ["T-000002"])

    def test_blocker_done_is_clear(self):
        write_card(self.tmp, "T-000002", state="Done")
        p = write_card(self.tmp, "T-000001", blocked_by="T-000002")
        self.assertEqual(Handler._pending_blockers(self.tmp, p), [])

    def test_mixed_reports_only_pending(self):
        write_card(self.tmp, "T-000002", state="Done")
        write_card(self.tmp, "T-000003", state="Review")
        p = write_card(self.tmp, "T-000001", blocked_by="T-000002, T-000003")
        self.assertEqual(Handler._pending_blockers(self.tmp, p), ["T-000003"])

    def test_unknown_blocker_counts_as_pending(self):
        p = write_card(self.tmp, "T-000001", blocked_by="T-000099")
        self.assertEqual(Handler._pending_blockers(self.tmp, p), ["T-000099"])


if __name__ == "__main__":
    unittest.main()
