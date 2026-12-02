import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.r02_budget_gate import BudgetGate, DEADLINE, RESERVE, RUN_LIMIT


class BudgetGateTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'ledger.json'
        self.gate = BudgetGate(self.path, single_writer=True)
        self.gate.initialize()
        clock = patch('scripts.r02_budget_gate.time.time', return_value=DEADLINE - RESERVE)
        self.clock = clock.start()
        self.addCleanup(clock.stop)

    @staticmethod
    def evidence(intent, job, *, status='DONE', started=True):
        header = f'Job <{job}>, Job Name <p3-{intent["run_id"]}>, Status <{status}>'
        start = '\nSat Dec 5 18:00:00: Started on 4 Hosts/Processors' if started else ''
        return header + start

    def settle(self, intent, job, seconds):
        self.gate.settle(intent['run_id'], str(job), seconds, self.evidence(intent, job))

    def test_one_in_flight_and_duplicate_intent(self):
        first = self.gate.reserve('r02', 4051, 0)
        self.assertEqual(first['reserve_seconds'], 390)
        self.assertEqual(first['run_limit_seconds'], 360)
        with self.assertRaisesRegex(ValueError, 'in flight'):
            self.gate.reserve('r02', 4051, 1)
        self.settle(first, 123, 60)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.gate.reserve('r02', 4051, 0)

    def test_restart_keeps_lost_receipt_reserved(self):
        intent = self.gate.reserve('r02', 4051, 0)
        restarted = BudgetGate(self.path, single_writer=True)
        self.assertEqual(restarted.inspect()['jobs'][intent['run_id']]['status'], 'INTENT')
        with self.assertRaisesRegex(ValueError, 'in flight'):
            restarted.reserve('r02', 4051, 1)
        restarted.record_job(intent['run_id'], '143')
        restarted.record_job(intent['run_id'], '143')
        with self.assertRaisesRegex(ValueError, 'different'):
            restarted.record_job(intent['run_id'], '144')
        self.settle(intent, 143, 132)
        self.assertEqual(restarted.inspect()['jobs'][intent['run_id']]['actual_seconds'], 132)

    def test_missing_mismatched_and_nonterminal_evidence_do_not_release(self):
        intent = self.gate.reserve('r02', 4051, 0)
        run = intent['run_id']
        self.gate.record_job(run, '111')
        for raw in ('', self.evidence(intent, 222), self.evidence(intent, 111, status='RUN'),
                    self.evidence({'run_id': 'other'}, 111)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.gate.settle(run, '111', 50, raw)
        self.assertEqual(self.gate.inspect()['jobs'][run]['status'], 'SUBMITTED')

    def test_deadline_boundary_and_late_reconciliation(self):
        self.assertEqual(RESERVE, RUN_LIMIT + 30)
        intent = self.gate.reserve('r02', 4051, 0)
        self.clock.return_value = DEADLINE + 100
        self.settle(intent, 123, 60)
        self.clock.return_value = DEADLINE - RESERVE + 1
        with self.assertRaisesRegex(ValueError, 'deadline'):
            self.gate.reserve('r02', 4051, 1)

    def test_budget_at_cap_and_one_second_above(self):
        for first_seconds in (366, 367):
            with self.subTest(first_seconds=first_seconds):
                self.path = self.path.with_name(f'budget-{first_seconds}.json')
                self.gate = BudgetGate(self.path, single_writer=True)
                self.gate.initialize()
                for index in range(19):
                    seed, task = 4051 + index // 10, index % 10
                    intent = self.gate.reserve('r02', seed, task)
                    self.settle(intent, index + 1, first_seconds if index == 0 else 358)
                if first_seconds == 366:
                    self.gate.reserve('r02', 4052, 9)  # 366 + 18 * 358 + 390 = 7200.
                else:
                    with self.assertRaisesRegex(ValueError, 'budget'):
                        self.gate.reserve('r02', 4052, 9)

    def test_overrun_is_charged_and_blocks_new_reservations(self):
        intent = self.gate.reserve('r02', 4051, 0)
        self.settle(intent, 123, 391)
        self.assertEqual(self.gate.inspect()['jobs'][intent['run_id']]['actual_seconds'], 391)
        with self.assertRaisesRegex(ValueError, 'overrun'):
            self.gate.reserve('r02', 4051, 1)

    def test_r03_requires_completed_r02_and_explicit_pm_decision(self):
        with self.assertRaisesRegex(ValueError, 'eligible'):
            self.gate.reserve('r03', 4051, 0)
        with self.assertRaisesRegex(ValueError, 'complete R02'):
            self.gate.authorize_r03('review: hypothetical')
        for index in range(20):
            intent = self.gate.reserve('r02', 4051 + index // 10, index % 10)
            self.settle(intent, index + 1, 100)
        with self.assertRaisesRegex(ValueError, 'eligible'):
            self.gate.reserve('r03', 4051, 0)
        self.gate.authorize_r03('independent-review.md#v4-eligible')
        self.assertTrue(self.gate.reserve('r03', 4051, 0)['run_id'].startswith('r03-'))


if __name__ == '__main__':
    unittest.main()
