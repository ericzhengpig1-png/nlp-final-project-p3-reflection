"""No-model checks for the frozen R02 triplet; run with P3_EXPERIMENT=r02."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import run_experiment as experiment
from scripts.merge_screening import merge_runs
from scripts.run_baseline import run_task
from src.reflection.instructions import reflection_prompt
from tests.test_baseline import ScriptedModel


@unittest.skipUnless(os.getenv("P3_EXPERIMENT") == "r02", "Set P3_EXPERIMENT=r02")
class R02Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = experiment.load_inputs()

    def test_frozen_pins_and_instruction_only(self):
        protocol, _, tasks, instructions, _, assets = self.inputs
        r01 = json.loads((experiment.ROOT / "configs/r01.json").read_bytes())
        for key in ("baseline_sha256", "registry_sha256", "seeds"):
            self.assertEqual(protocol[key], r01[key])
        self.assertEqual(protocol["conditions"]["B"], r01["conditions"]["B"])
        self.assertIsNone(protocol["conditions"]["A"])
        self.assertEqual(protocol["conditions"]["S1v3"]["sha256"],
                         "bc10c9830c9a28a0c3b44bf9a5a55addc22f68aaa90678fa2873bee5896807c5")
        registry = json.loads(experiment.REGISTRY_PATH.read_bytes())
        self.assertEqual(tasks, registry["development"])
        self.assertFalse(set(tasks) & set(registry["held_out"]))
        query = assets[1]
        scenario, memory = "Here is the task: failed trajectory\nSTATUS: FAIL", ["Previous plan"]
        original = query(scenario, memory)
        self.assertEqual(reflection_prompt(query, scenario, memory, instructions["S1v3"]),
                         instructions["S1v3"] + original[len(instructions["B"]):])

    def test_sixty_slots_are_twenty_matched_shards(self):
        tasks = self.inputs[2]
        conditions = ("A", "B", "S1v3")
        schedule = experiment.make_schedule(tasks, (4051, 4052))
        self.assertEqual(len(schedule), 60)
        self.assertEqual(Counter((row["seed"], row["task_id"]) for row in schedule),
                         Counter({(seed, task): 3 for seed in (4051, 4052) for task in tasks}))
        shards = [experiment.make_schedule([task], [seed], task_offset=index)
                  for seed in (4051, 4052) for index, task in enumerate(tasks)]
        self.assertEqual(len(shards), 20)
        self.assertEqual([row for shard in shards for row in shard], schedule)
        self.assertTrue(all({row["condition"] for row in shard} == set(conditions) for shard in shards))
        for invalid in (("A", "B"), ("B", "A", "S1v3"), ("A", "B", "S1v2")):
            with self.subTest(conditions=invalid), self.assertRaisesRegex(ValueError, "all frozen conditions"):
                experiment.make_schedule(tasks, [4051], invalid)
        with self.assertRaisesRegex(ValueError, "ordered subset"):
            experiment.make_schedule(tasks, [4053])

    def test_check_only_and_school_shard_guards(self):
        with patch.dict(os.environ, {"JH_JOBID": ""}), patch.object(experiment, "LlamaServer") as model, \
                patch.object(experiment, "run_task") as task:
            for args, units in (([], 60), (["--task-index", "9", "--seeds", "4052"], 3)):
                with patch.object(sys, "argv", ["run_experiment.py", "--check-only", *args]), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    experiment.main()
                result = json.loads(out.getvalue())
                self.assertEqual((result["units"], result["model_requests"]), (units, 0))
                self.assertEqual(result["conditions"], ["A", "B", "S1v3"])
            for args, message in ((["--run-id", "not-scheduled", "--task-index", "0", "--seeds", "4051"],
                                  "R02 requires a scheduled school GPU shard"),
                                  (["--check-only", "--smoke"], "R02 requires a scheduled school GPU shard"),
                                  (["--check-only", "--conditions", "A", "B", "S1v2"], "invalid choice")):
                with patch.object(sys, "argv", ["run_experiment.py", *args]), \
                        contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
                    experiment.main()
                self.assertIn(message, err.getvalue())
            model.assert_not_called()
            task.assert_not_called()
        with patch.dict(os.environ, {"JH_JOBID": "123"}), \
                patch.object(sys, "argv", ["run_experiment.py", "--run-id", "no-shard"]), \
                contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            experiment.main()
        self.assertIn("R02 requires a scheduled school GPU shard", err.getvalue())

    def test_rejects_bad_prompt_hash_and_wrong_split(self):
        protocol = self.inputs[0]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prompt_path = root / "instruction.txt"
            prompt_path.write_text("Changed candidate instruction.\n", encoding="utf-8")
            protocol_path = root / "r02.json"
            conditions = {**protocol["conditions"],
                          "S1v3": {**protocol["conditions"]["S1v3"], "file": str(prompt_path)}}
            protocol_path.write_text(json.dumps({**protocol, "conditions": conditions}), encoding="utf-8")
            with patch.object(experiment, "PROTOCOL_PATH", protocol_path), \
                    self.assertRaisesRegex(ValueError, "Frozen file hash mismatch: .*instruction"):
                experiment.load_inputs()

            registry_path = root / "registry.json"
            registry = json.loads(experiment.REGISTRY_PATH.read_bytes())
            registry["development"][0] = registry["development"][0].replace("/valid_seen/", "/valid_unseen/")
            changed_registry = json.dumps(registry).encode()
            registry_path.write_bytes(changed_registry)
            protocol_path.write_text(json.dumps({**protocol, "registry_sha256": experiment.sha256(changed_registry)}),
                                     encoding="utf-8")
            with patch.object(experiment, "PROTOCOL_PATH", protocol_path), \
                    patch.object(experiment, "REGISTRY_PATH", registry_path), \
                    self.assertRaisesRegex(ValueError, "valid_seen"):
                experiment.load_inputs()

    def test_real_environment_and_scripted_outputs_preserve_first_attempt(self):
        _, config, tasks, instructions, games, assets = self.inputs
        resets, first_calls = {}, []
        for condition in experiment.CONDITIONS:
            calls = ScriptedModel(lambda context: ("inventory", "look")[context["policy_turn"] % 2])
            trace = []
            outcome = run_task(games[tasks[0]], condition, config, assets, calls,
                               lambda event, **fields: trace.append((event, fields)), resets,
                               instructions[condition] if condition == "S1v3" else None)
            self.assertEqual(outcome, [False, False, False])
            self.assertEqual([f["env_actions"] for e, f in trace if e == "attempt_end"], [30] * 3)
            reflections = [prompt for kind, _, prompt in calls.calls if kind == "reflection"]
            self.assertEqual(len(reflections), 0 if condition == "A" else 2)
            self.assertTrue(all(prompt.startswith(instructions[condition] + " Here are two examples:")
                                for prompt in reflections))
            first_calls.append(calls.calls[:30])
        self.assertTrue(all(calls == first_calls[0] for calls in first_calls))
        for condition, instruction in (("S1v3", None), ("B", instructions["S1v3"])):
            with self.assertRaisesRegex(ValueError, "Only candidate conditions"):
                run_task(None, condition, None, None, None, None, {}, instruction)

    def test_no_model_merge_rejects_missing_and_partial_shards(self):
        def scripted_task(game, condition, config, assets, model, record, resets, reflection_instruction=None):
            record("model_request", kind="action", seed=config["seed"] + 1, prompt_sha256="same", attempt=1)
            return [False, condition == "S1v3"]

        with tempfile.TemporaryDirectory() as directory, patch.object(experiment, "LlamaServer"), \
                patch.object(experiment, "run_task", side_effect=scripted_task), \
                patch.object(experiment, "git", side_effect=lambda *a: "" if a[0] == "status" else "test"), \
                contextlib.redirect_stdout(io.StringIO()):
            root = Path(directory)
            paths = []
            for seed in experiment.SEEDS:
                for index in range(experiment.TASK_COUNT):
                    path = root / f"{seed}-{index}"
                    experiment.execute(path, "http://unused", [seed],
                                       experiment.select_inputs(self.inputs, task_index=index), task_index=index)
                    paths.append(path)
            manifest = json.loads((paths[0] / "manifest.json").read_bytes())
            self.assertEqual(manifest["experiment_label"], "original-development-r02-s1v3")
            self.assertEqual(manifest["protocol"]["protocol"], "r02-s1-grounded-action-v3")
            merged = merge_runs(paths, root / "merged")
            self.assertEqual((merged["completed_units"], merged["expected_units"]), (60, 60))
            self.assertEqual(merged["experiment_label"], manifest["experiment_label"])
            self.assertEqual(merged["all_cost_including_incomplete"]["model_calls"], 60)
            self.assertTrue(all(merged["paired"][str(seed)]["S1v3"]["B"]["paired_tasks"] == 10
                                for seed in experiment.SEEDS))
            with self.assertRaisesRegex(ValueError, "Missing units"):
                merge_runs(paths[:-1], root / "missing")

            def fail_after_first(*args, **kwargs):
                if args[1] == "B":
                    args[5]("model_request", kind="action", seed=4052, prompt_sha256="same", attempt=1)
                    raise KeyboardInterrupt("injected")
                return scripted_task(*args, **kwargs)

            partial = root / "partial"
            with patch.object(experiment, "run_task", side_effect=fail_after_first), self.assertRaises(KeyboardInterrupt):
                experiment.execute(partial, "http://unused", [4051],
                                   experiment.select_inputs(self.inputs, task_index=0), task_index=0)
            summary = json.loads((partial / "summary.json").read_bytes())
            self.assertEqual((summary["status"], summary["completed_units"], summary["expected_units"]),
                             ("interrupted", 1, 3))
            self.assertIsNone(summary["mean_over_requested_seeds"])
            self.assertEqual(summary["all_cost_including_incomplete"]["model_calls"], 2)
            with self.assertRaisesRegex(ValueError, "Only complete"):
                merge_runs([partial] + paths[1:], root / "partial-merge")


if __name__ == "__main__":
    unittest.main()
