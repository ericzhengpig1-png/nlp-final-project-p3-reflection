"""No-model checks of held-out selection and evaluation denominators."""
import json
import unittest
from unittest.mock import patch

from scripts import run_heldout


class HeldoutProtocolTest(unittest.TestCase):
    def test_preflight_uses_all_original_heldout_tasks_without_model_requests(self):
        with patch.object(run_heldout, 'LlamaServer', side_effect=AssertionError('No model in preflight')):
            _, _, games, frozen = run_heldout.prepare()
        registry = json.loads((run_heldout.ROOT/'configs/task_registry.json').read_bytes())
        self.assertEqual(list(games), registry['held_out'])
        self.assertEqual(len(games), 30)
        self.assertFalse(set(games) & set(registry['development']))
        self.assertEqual(frozen['candidate_position'], 'before-plan')
        self.assertEqual(frozen['seed'], 4051)

    def test_pilot_cannot_expose_a_heldout_task(self):
        _, _, games, frozen = run_heldout.prepare(pilot=True)
        registry = json.loads((run_heldout.ROOT/'configs/task_registry.json').read_bytes())
        self.assertEqual(list(games), registry['development'][:1])
        self.assertFalse(set(games) & set(registry['held_out']))
        self.assertEqual(frozen['mode'], 'development_pilot')

    def test_recovery_uses_each_conditions_actual_initial_failures(self):
        outcomes = {'A': [[True], [False, False, False], [False, True]],
                    'B': [[False, True], [False, False, True], [False, False, False]],
                    'C': [[True], [True], [False, True]]}
        rows = [{'seed':4051, 'task_id':str(i), 'condition':c, 'attempts':a}
                for c, tasks in outcomes.items() for i, a in enumerate(tasks)]
        stats=run_heldout.summarize(rows,[4051],3,run_heldout.CONDITIONS)['per_seed']['4051']
        self.assertEqual((stats['A']['recovered'],stats['A']['initial_failures']),(1,2))
        self.assertEqual((stats['B']['recovered'],stats['B']['initial_failures']),(2,3))
        self.assertEqual((stats['C']['recovered'],stats['C']['initial_failures']),(1,1))


if __name__=='__main__':unittest.main()
