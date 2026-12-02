"""PM-owned R02/R03 ledger. Never contacts UniScheduler or starts a model.

Initialize one shared path once. Reserve before jsub and record its job ID
only after a receipt or positive reconciliation. An unknown receipt stays
reserved. Settle from PM-verified raw `jjobs -l` and measured allocation time.
The controller must separately enforce the same deadline at queue/start time.
"""

import json
import os
import re
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None


CAP = 7200
RUN_LIMIT = 360
RESERVE = 390  # Admission cushion, not a guaranteed allocation/billing maximum.
DEADLINE = 1796472000  # 2026-12-05 20:00 Asia/Shanghai
ACTIVE = ('INTENT', 'SUBMITTED')


class BudgetGate:
    def __init__(self, path, *, single_writer=False):
        if fcntl is None and not single_writer:
            raise RuntimeError('flock unavailable: explicitly guarantee a single writer')
        self.path = Path(path).resolve()

    @contextmanager
    def _locked(self):
        # Lock an inode that is not replaced by the atomic ledger write.
        with self.path.with_suffix(self.path.suffix + '.lock').open('a') as lock:
            if fcntl is not None:
                fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _read(self):
        return json.loads(self.path.read_bytes())

    def _write(self, state):
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as out:
            temp = Path(out.name)
        try:
            with temp.open('wb') as out:
                out.write((json.dumps(state, ensure_ascii=False, indent=2) + '\n').encode())
                out.flush()
                os.fsync(out.fileno())
            os.replace(temp, self.path)
            if fcntl is not None:
                directory = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
        finally:
            temp.unlink(missing_ok=True)

    def initialize(self):
        with self._locked():
            if self.path.exists():
                raise ValueError('ledger already exists; inspect it to resume')
            self._write({'r03_decision': None, 'jobs': {}})

    def inspect(self):
        with self._locked():
            return self._read()

    def reserve(self, round_id, seed, task_index):
        if (round_id not in ('r02', 'r03') or seed not in (4051, 4052)
                or type(seed) is not int or type(task_index) is not int or not 0 <= task_index < 10):
            raise ValueError('only R02/R03, original seeds 4051/4052 and task indices 0..9')
        run = f'{round_id}-20261203-s{seed}-t{task_index}'
        with self._locked():
            state = self._read()
            jobs = state['jobs']
            if run in jobs:
                raise ValueError('intent already exists')
            if any(job['status'] in ACTIVE for job in jobs.values()):
                raise ValueError('a reservation is still in flight')
            if round_id == 'r03' and state['r03_decision'] is None:
                raise ValueError('R03 is not eligible')
            now = time.time()
            if now + RESERVE > DEADLINE:
                raise ValueError('deadline cannot accommodate a new reservation')
            charged = [job['actual_seconds'] for job in jobs.values()]
            if any(seconds > RESERVE for seconds in charged):
                raise ValueError('prior allocation overrun requires a PM review; no new reservations')
            if sum(charged) + RESERVE > CAP:
                raise ValueError('budget cannot accommodate a new reservation')
            intent = {'round': round_id, 'seed': seed, 'task_index': task_index,
                      'run_id': run, 'status': 'INTENT', 'reserved_at': now, 'job_id': None,
                      'reserve_seconds': RESERVE, 'run_limit_seconds': RUN_LIMIT}
            jobs[run] = intent
            self._write(state)
            return intent

    @staticmethod
    def _job(jobs, run, job_id):
        if not isinstance(job_id, str) or not re.fullmatch(r'[1-9][0-9]*', job_id):
            raise ValueError('expected a numeric scheduler job ID')
        job = jobs[run]
        if job['job_id'] not in (None, job_id):
            raise ValueError('intent is already bound to a different scheduler job')
        if any(key != run and other['job_id'] == job_id for key, other in jobs.items()):
            raise ValueError('scheduler job ID already belongs to another intent')
        return job

    def record_job(self, run, job_id):
        with self._locked():
            state = self._read()
            job = self._job(state['jobs'], run, job_id)
            if job['status'] == 'INTENT':
                job.update(status='SUBMITTED', job_id=job_id)
                self._write(state)

    def settle(self, run, job_id, actual_seconds, evidence):
        """PM supplies scheduler allocation seconds, not wrapper or inference time."""
        if type(actual_seconds) is not int or actual_seconds < 0 or not isinstance(evidence, str):
            raise ValueError('nonnegative integer allocation seconds and raw scheduler evidence required')
        headers = re.findall(r'\bJob\s*<([0-9]+)>,\s*Job Name\s*<([^>]+)>', evidence)
        statuses = re.findall(r'\bStatus\s*<([^>]+)>', evidence)
        started = bool(re.search(r'\bStarted\s+on\b', evidence))
        if (len(headers) != 1 or headers[0][0] != job_id
                or ''.join(headers[0][1].split()) != f'p3-{run}'
                or statuses not in (['DONE'], ['EXIT']) or started != (actual_seconds > 0)
                or statuses == ['DONE'] and not started):
            raise ValueError('terminal scheduler evidence does not match intent, job or allocation')
        with self._locked():
            state = self._read()
            job = self._job(state['jobs'], run, job_id)
            if job['status'] not in ACTIVE:
                raise ValueError('intent already settled')
            job.update(status=statuses[0], job_id=job_id, actual_seconds=actual_seconds,
                       scheduler_evidence=evidence)
            self._write(state)

    def authorize_r03(self, decision):
        """Record the PM's evidence reference after independent review of R02."""
        if not isinstance(decision, str) or not decision.strip():
            raise ValueError('R03 requires a PM eligibility decision with evidence reference')
        with self._locked():
            state = self._read()
            r02 = [job for job in state['jobs'].values() if job['round'] == 'r02']
            if len(r02) != 20 or any(job['status'] != 'DONE' for job in r02):
                raise ValueError('R03 requires complete R02 scheduling evidence')
            if state['r03_decision'] is not None:
                raise ValueError('R03 eligibility has already been recorded')
            state['r03_decision'] = decision
            self._write(state)
