import json, os, tempfile, shutil, unittest, importlib.util, re
from datetime import datetime, timezone

ROOT=os.path.dirname(os.path.abspath(__file__))
spec=importlib.util.spec_from_file_location('sync_board', os.path.join(ROOT,'scripts','sync-board.py'))
sb=importlib.util.module_from_spec(spec); spec.loader.exec_module(sb)

class TestSteer(unittest.TestCase):
    def test_parse_steer_and_timeline(self):
        d=tempfile.mkdtemp()
        p=os.path.join(d,'T-000001-x.md')
        tl=[{"at":"2026-01-01T00:00:00+00:00","event":"Reached 12/12 auto rounds (needs human)"}]
        with open(p,'w') as f:
            f.write('# T-000001 - X\n\n- State: Planned\n- Auto rounds: 12\n- Steer: please focus on AC\n- Timeline: '+json.dumps(tl)+'\n- Goal: g\n- Acceptance criteria:\n  - [ ] a\n')
        t=sb.parse(p)
        self.assertEqual(t['steer'],'please focus on AC')
        self.assertEqual(t['timeline'], tl)
        self.assertEqual(t['autoRounds'], 12)
        shutil.rmtree(d)

    def test_parse_bad_timeline_tolerant(self):
        d=tempfile.mkdtemp(); p=os.path.join(d,'T-000002-x.md')
        with open(p,'w') as f: f.write('# T-000002 - X\n\n- State: Backlog\n- Timeline: not-json\n- Goal: g\n- Acceptance criteria:\n  - [ ] a\n')
        t=sb.parse(p)
        self.assertEqual(t['timeline'], [])
        shutil.rmtree(d)

if __name__=='__main__':
    unittest.main()

import threading, http.client
import server

class FakeHandler(server.Handler):
    def log_message(self, *a): pass

class TestSteerEndpoint(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.mkdtemp()
        self.old_tasks=server.KANBAN_DIR
        self.old_sync=server.SYNC_BOARD
        self.old_root=server.ROOT
        self.old_resync=server.resync_board
        server.KANBAN_DIR=os.path.join(self.tmp,'kanban')
        os.makedirs(server.KANBAN_DIR, exist_ok=True)
        server.SYNC_BOARD=os.path.join(ROOT,'scripts','sync-board.py')
        server.ROOT=ROOT
        server.resync_board=lambda *a: None
        self.card=os.path.join(server.KANBAN_DIR,'T-000001-test.md')
        with open(self.card,'w') as f:
            f.write('# T-000001 - Test\n\n- State: Planned\n- Trigger:\n- Hold:\n- Owner chain:\n- Planner runs: 0\n- Challenger runs: 0\n- Auto rounds: 12\n- Last: challenger\n- Picked up at:\n- First challenged at:\n- Done at:\n- Picked up by:\n- First challenged by:\n- Goal: g\n- Acceptance criteria:\n  - [ ] a\n- Plan: p\n- Challenger verdict: revise\n- Implementation notes: (filled by Editor)\n- Review findings: (filled by Reviewer)\n- Done: \n')
        from http.server import ThreadingHTTPServer
        self.httpd=ThreadingHTTPServer(('127.0.0.1',0), FakeHandler)
        self.port=self.httpd.server_port
        self.t=threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.t.start()
    def tearDown(self):
        self.httpd.shutdown(); self.httpd.server_close()
        server.KANBAN_DIR=self.old_tasks; server.SYNC_BOARD=self.old_sync; server.ROOT=self.old_root; server.resync_board=self.old_resync
        shutil.rmtree(self.tmp)
    def post(self, path, body):
        conn=http.client.HTTPConnection('127.0.0.1', self.port)
        b=json.dumps(body)
        conn.request('POST', path, body=b, headers={'Content-Type':'application/json'})
        r=conn.getresponse(); data=r.read().decode(); conn.close()
        return r.status, json.loads(data)
    def test_stuck_steer_resets_and_logs(self):
        st, body=self.post('/api/tasks/T-000001/steer', {'prompt':'focus on AC mapping'})
        self.assertEqual(st,200)
        self.assertTrue(body['reset'])
        with open(self.card) as f: c=f.read()
        self.assertIn('- Auto rounds: 0', c)
        self.assertIn('- Steer: focus on AC mapping', c)
        self.assertIn('Reached 12/12 auto rounds (needs human)', c)
        self.assertIn('- Trigger: kanban-challenger', c)  # NEXT_AGENT[Planned]
        m=re.search(r'(?m)^- Timeline: (.*)$', c)
        self.assertIsNotNone(m)
        ev=json.loads(m.group(1))
        self.assertEqual(ev[0]['event'],'Reached 12/12 auto rounds (needs human)')
    def test_non_stuck_resets_and_requeues(self):
        with open(self.card) as f: c=f.read()
        c=c.replace('- Auto rounds: 12','- Auto rounds: 3').replace('- Trigger:','- Trigger: kanban-challenger')
        with open(self.card,'w') as f: f.write(c)
        st, body=self.post('/api/tasks/T-000001/steer', {'prompt':'nudge'})
        self.assertEqual(st,200); self.assertTrue(body['reset'])
        with open(self.card) as f: c=f.read()
        self.assertIn('- Auto rounds: 0', c)
        self.assertIn('- Trigger: kanban-challenger', c)
        self.assertIn('- Steer: nudge', c)
        self.assertNotIn('Reached 12/12', c)
    def test_done_rejected(self):
        with open(self.card) as f: c=f.read()
        c=c.replace('- State: Planned','- State: Done')
        with open(self.card,'w') as f: f.write(c)
        st, _=self.post('/api/tasks/T-000001/steer', {'prompt':'x'})
        self.assertEqual(st,409)
    def test_empty_rejected(self):
        st, _=self.post('/api/tasks/T-000001/steer', {'prompt':'  '})
        self.assertEqual(st,400)
