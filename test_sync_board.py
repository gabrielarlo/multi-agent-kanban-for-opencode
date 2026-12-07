"""Board sync: the Archived flag on a card survives sync-board parsing."""
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location(
    "sync_board", os.path.join(HERE, "scripts", "sync-board.py"))
sync_board = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync_board)

CARD = """# T-999 - Archive test

- State: {state}
- Archived: {archived}
- Goal: test
- Acceptance criteria:
  - [ ] one
"""


class TestSyncBoardAc(unittest.TestCase):
    def parse_ac(self, items):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "T-998-ac.md")
            with open(path, "w") as f:
                f.write("# T-998 - ac\n\n- State: Backlog\n- Acceptance criteria:\n"
                        + "".join("  - %s\n" % i for i in items))
            return sync_board.parse(path)["ac"]

    def test_ac_marks_parse_to_text_and_done(self):
        self.assertEqual(self.parse_ac(["[ ] todo", "[x] done", "[X] also done"]), [
            {"text": "todo", "done": False},
            {"text": "done", "done": True},
            {"text": "also done", "done": True},
        ])


class TestSyncBoardArchived(unittest.TestCase):
    def parse(self, state, archived):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "T-999-archive-test.md")
            with open(path, "w") as f:
                f.write(CARD.format(state=state, archived=archived))
            return sync_board.parse(path)

    def test_archived_done_survives_sync(self):
        self.assertTrue(self.parse("Done", "yes")["archived"])

    def test_unarchived_card_stays_visible(self):
        self.assertFalse(self.parse("Done", "")["archived"])
        self.assertFalse(self.parse("Done", "no")["archived"])

    def test_archived_flag_carried_for_any_state(self):
        # The flag is data; Done-only gating belongs to the archive action.
        self.assertTrue(self.parse("Review", "yes")["archived"])


if __name__ == "__main__":
    unittest.main()
