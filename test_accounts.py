import unittest

from accounts import AccountStore


class TestAccounts(unittest.TestCase):
    def setUp(self):
        self.store = AccountStore()
        self.store.add_account(1, "Acme")
        self.store.add_contact(10, 1)
        self.store.add_invoice(20, 1)

    def test_only_admins_can_archive(self):
        with self.assertRaises(PermissionError):
            self.store.archive_account(1, "user", 99)
        # admin ok
        self.store.archive_account(1, "admin", 7)
        self.assertTrue(self.store.get_account(1).archived)

    def test_account_genuinely_archived(self):
        self.store.archive_account(1, "admin", 7)
        acc = self.store.get_account(1)
        self.assertTrue(acc.archived)
        self.assertIsNotNone(acc.archived_at)
        self.assertEqual(acc.archived_by, 7)

    def test_child_items_archived_too(self):
        self.store.archive_account(1, "admin", 7)
        self.assertTrue(self.store.contacts_archived(1))
        self.assertTrue(self.store.invoices_archived(1))

    def test_idempotent_rearchive(self):
        self.store.archive_account(1, "admin", 7)
        first = self.store.get_account(1)
        self.store.archive_account(1, "admin", 7)
        second = self.store.get_account(1)
        self.assertEqual(first.archived_at, second.archived_at)
        self.assertEqual(first.archived_by, second.archived_by)

    def test_no_state_change_without_explicit_call(self):
        acc = self.store.get_account(1)
        self.assertFalse(acc.archived)
        self.assertIsNone(acc.archived_at)
        self.assertIsNone(acc.archived_by)
        # contacts/invoices remain unarchived
        rows = self.store.conn.execute("SELECT archived FROM contacts WHERE account_id=1").fetchall()
        self.assertTrue(all(r[0] == 0 for r in rows))
        rows = self.store.conn.execute("SELECT archived FROM invoices WHERE account_id=1").fetchall()
        self.assertTrue(all(r[0] == 0 for r in rows))


if __name__ == "__main__":
    unittest.main()
