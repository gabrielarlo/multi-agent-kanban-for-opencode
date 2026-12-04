import os, tempfile, unittest

from queue import QueueStore, QueueError


class TestQueue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, 'queue.json')
        self.store = QueueStore(path=self.path)

    def test_enqueue(self):
        qid, deduped = self.store.enqueue('p1', 'planner', 'T-1')
        self.assertFalse(deduped)
        self.assertTrue(qid.startswith('Q-'))
        items = self.store.list_queue()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['status'], 'queued')

    def test_duplicate_guard_queued(self):
        qid1, _ = self.store.enqueue('p1', 'planner', 'T-1')
        qid2, deduped = self.store.enqueue('p1', 'planner', 'T-1')
        self.assertTrue(deduped)
        self.assertEqual(qid1, qid2)
        self.assertEqual(len(self.store.list_queue()), 1)

    def test_duplicate_guard_running(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        self.store.claim(qid)
        qid2, deduped = self.store.enqueue('p1', 'planner', 'T-1')
        self.assertTrue(deduped)
        self.assertEqual(qid, qid2)

    def test_fifo_order(self):
        a, _ = self.store.enqueue('p1', 'planner', 'T-1')
        b, _ = self.store.enqueue('p1', 'planner', 'T-2')
        self.assertEqual(self.store.peek_next('planner', 'p1'), a)
        self.store.claim(a)
        self.assertIsNone(self.store.peek_next('planner', 'p1'))
        self.store.mark_done(a)
        self.assertEqual(self.store.peek_next('planner', 'p1'), b)

    def test_fifo_two_projects(self):
        a, _ = self.store.enqueue('p1', 'planner', 'T-1')
        b, _ = self.store.enqueue('p2', 'planner', 'T-2')
        self.assertEqual(self.store.peek_next('planner', 'p1'), a)
        self.assertEqual(self.store.peek_next('planner', 'p2'), b)

    def test_one_at_a_time_cap(self):
        a, _ = self.store.enqueue('p1', 'planner', 'T-1')
        self.store.claim(a)
        b, _ = self.store.enqueue('p1', 'planner', 'T-2')
        self.assertIsNone(self.store.peek_next('planner', 'p1'))

    def test_cancel_queued(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        self.store.cancel(qid)
        self.assertEqual(self.store.list_queue(status='cancelled')[0]['id'], qid)

    def test_cancel_running_raises(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        self.store.claim(qid)
        with self.assertRaises(QueueError):
            self.store.cancel(qid)

    def test_cancel_unknown_raises(self):
        with self.assertRaises(KeyError):
            self.store.cancel('Q-999999')

    def test_claim_cas(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        self.assertEqual(self.store.claim(qid), qid)
        self.assertIsNone(self.store.claim(qid))

    def test_reconcile_requeues(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        self.store.claim(qid)
        actions = self.store.reconcile(set())
        self.assertEqual(actions, [(qid, 'requeued')])
        item = self.store.list_queue()[0]
        self.assertEqual(item['status'], 'queued')
        self.assertEqual(item['attempts'], 2)

    def test_reconcile_fails_after_3(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        actions = []
        for _ in range(5):
            self.store.claim(qid)
            actions = self.store.reconcile(set())
            item = self.store.list_queue()[0]
            if item['status'] == 'failed':
                break
        self.assertEqual(actions, [(qid, 'failed')])
        item = self.store.list_queue()[0]
        self.assertEqual(item['status'], 'failed')

    def test_persistence_reload(self):
        qid, _ = self.store.enqueue('p1', 'planner', 'T-1')
        store2 = QueueStore(path=self.path)
        items = store2.list_queue()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['id'], qid)


if __name__ == '__main__':
    unittest.main()
