"""Offline byte-level checks for moving just the candidate instruction block."""
import unittest

from src.reflection.instructions import ORIGINAL, reflection_prompt


CUE = "\n\nNew plan:"
INSTRUCTION = "Write a short retry plan. Give only the plan."


def query(scenario, memory):
    core = "Here are two examples:\n\nNew plan: example one\nNew plan: example two\n\n" + scenario
    if memory:
        core += "\n\nPlans from past attempts:\nTrial #0: " + memory[0] + "\n"
    return ORIGINAL + " " + core + CUE


class LocalReflectionPositionTest(unittest.TestCase):
    def test_baseline_and_default_prefix_unchanged(self):
        scenario, memory = "Failed trajectory.\n\nSTATUS: FAIL\n\n#####", ["Earlier plan"]
        original = query(scenario, memory)
        self.assertEqual(reflection_prompt(query, scenario, memory, None), original)
        default = reflection_prompt(query, scenario, memory, INSTRUCTION)
        self.assertEqual(default, INSTRUCTION + original[len(ORIGINAL):])
        self.assertEqual(reflection_prompt(query, scenario, memory, INSTRUCTION, position="prefix"), default)

    def test_before_plan_is_exact_block_swap(self):
        scenario = "Failed trajectory.\n\nSTATUS: FAIL\n\n#####"
        for memory in ([], ["New plan: earlier plan"]):
            with self.subTest(memory=memory):
                original = query(scenario, memory)
                prefix = reflection_prompt(query, scenario, memory, INSTRUCTION)
                placed = reflection_prompt(query, scenario, memory, INSTRUCTION, position="before-plan")
                tail = " " + INSTRUCTION + CUE
                self.assertTrue(placed.endswith(tail))
                self.assertEqual(placed[:-len(tail)] + CUE, original[len(ORIGINAL) + 1:])
                self.assertEqual(len(placed.encode()), len(prefix.encode()))
                self.assertEqual(INSTRUCTION + " " + placed[:-len(tail)] + CUE, prefix)

    def test_before_plan_requires_exact_final_cue(self):
        with self.assertRaisesRegex(ValueError, "plan cue"):
            reflection_prompt(lambda *_: query("failure", []) + "\n", "failure", [],
                              INSTRUCTION, position="before-plan")
        with self.assertRaisesRegex(ValueError, "position"):
            reflection_prompt(query, "failure", [], INSTRUCTION, position="invalid")
