import unittest

from tickets import TicketStore


class TestTickets(unittest.TestCase):
    def setUp(self):
        self.store = TicketStore()
        self.store.add_ticket(1, "Open ticket", "Backlog")
        self.store.add_ticket(2, "Done ticket", "Done")

    def test_delete_non_done_succeeds(self):
        self.store.delete_ticket(1, confirm=True)
        self.assertIsNone(self.store.get_ticket(1))

    def test_delete_done_raises(self):
        with self.assertRaises(ValueError):
            self.store.delete_ticket(2, confirm=True)
        # ticket remains
        self.assertIsNotNone(self.store.get_ticket(2))

    def test_delete_without_confirm_raises(self):
        with self.assertRaises(ValueError):
            self.store.delete_ticket(1, confirm=False)
        self.assertIsNotNone(self.store.get_ticket(1))

    def test_delete_not_found_raises(self):
        with self.assertRaises(ValueError):
            self.store.delete_ticket(999, confirm=True)

    def test_done_state_genuine(self):
        self.store.delete_ticket(1, confirm=True)
        self.assertIsNone(self.store.get_ticket(1))
        self.assertEqual(self.store.get_ticket(2).state, "Done")

    def test_archive_done_succeeds(self):
        self.store.archive_ticket(2, confirm=True)
        t = self.store.get_ticket(2)
        self.assertTrue(t.archived)
        self.assertIsNotNone(t.archived_at)
        # archived Done ticket is still present, unlike delete
        self.assertIsNotNone(self.store.get_ticket(2))

    def test_archive_non_done_raises(self):
        with self.assertRaises(ValueError):
            self.store.archive_ticket(1, confirm=True)
        self.assertFalse(self.store.get_ticket(1).archived)

    def test_archive_without_confirm_raises(self):
        with self.assertRaises(ValueError):
            self.store.archive_ticket(2, confirm=False)
        self.assertFalse(self.store.get_ticket(2).archived)

    def test_rearchive_is_idempotent(self):
        self.store.archive_ticket(2, confirm=True)
        first = self.store.get_ticket(2).archived_at
        self.store.archive_ticket(2, confirm=True)
        self.assertEqual(first, self.store.get_ticket(2).archived_at)

    def test_archive_not_found_raises(self):
        with self.assertRaises(ValueError):
            self.store.archive_ticket(999, confirm=True)


if __name__ == "__main__":
    unittest.main()