import fcntl, json, os, tempfile, time

class QueueError(Exception):
    pass

class QueueStore:
    def __init__(self, path='kanban/queue.json'):
        self.path = path
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        if not os.path.exists(path):
            with open(path, 'w') as f:
                json.dump({'seq': 0, 'items': []}, f)

    def _locked(self, fn):
        with open(self.path, 'r+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                data = json.load(f)
            except Exception:
                data = {'seq': 0, 'items': []}
            res = fn(data)
            fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.path) or '.')
            with os.fdopen(fd, 'w') as tf:
                json.dump(data, tf)
                tf.flush()
                os.fsync(tf.fileno())
            os.replace(tmp, self.path)
            fcntl.flock(f, fcntl.LOCK_UN)
            return res

    def enqueue(self, project, agent, task):
        def fn(data):
            for it in data['items']:
                if it['project']==project and it['agent']==agent and it['task']==task and it['status'] in ('queued','running'):
                    return (it['id'], True)
            data['seq'] += 1
            qid = 'Q-%06d' % data['seq']
            item = {'id': qid, 'project': project, 'agent': agent, 'task': task,
                    'enqueuedAt': time.time(), 'attempts': 0, 'status': 'queued'}
            data['items'].append(item)
            return (qid, False)
        return self._locked(fn)

    def peek_next(self, agent, project):
        def fn(data):
            if any(it['project']==project and it['agent']==agent and it['status']=='running' for it in data['items']):
                return None
            cands = [it for it in data['items'] if it['project']==project and it['agent']==agent and it['status']=='queued']
            if not cands:
                return None
            cands.sort(key=lambda x: (x['enqueuedAt'], int(x['id'].split('-')[1])))
            return cands[0]['id']
        return self._locked(fn)

    def claim(self, qid):
        def fn(data):
            for it in data['items']:
                if it['id']==qid:
                    if it['status']!='queued':
                        return None
                    it['status']='running'
                    it['attempts'] += 1
                    return qid
            return None
        return self._locked(fn)

    def cancel(self, qid):
        def fn(data):
            for it in data['items']:
                if it['id']==qid:
                    if it['status']=='running':
                        raise QueueError('running')
                    if it['status']=='queued':
                        it['status']='cancelled'
                    return qid
            raise KeyError(qid)
        return self._locked(fn)

    def mark_done(self, qid):
        def fn(data):
            for it in data['items']:
                if it['id']==qid and it['status']=='running':
                    it['status']='done'
        self._locked(fn)

    def mark_failed(self, qid, reason=None):
        def fn(data):
            for it in data['items']:
                if it['id']==qid and it['status']=='running':
                    it['status']='failed'
                    if reason: it['reason']=reason
        self._locked(fn)

    def list_queue(self, project=None, agent=None, status=None):
        def fn(data):
            out=[]
            for it in data['items']:
                if project and it['project']!=project: continue
                if agent and it['agent']!=agent: continue
                if status and it['status']!=status: continue
                out.append(dict(it))
            return out
        return self._locked(fn)

    def reconcile(self, running_agents):
        actions=[]
        def fn(data):
            nonlocal actions
            for it in data['items']:
                if it['status']=='running':
                    if (it['project'], it['agent']) not in running_agents:
                        it['attempts'] += 1
                        if it['attempts'] > 3:
                            it['status']='failed'
                            actions.append((it['id'],'failed'))
                        else:
                            it['status']='queued'
                            actions.append((it['id'],'requeued'))
        self._locked(fn)
        return actions
