# Exact reflection prompts used in the P3 experiments

This file contains the **complete fixed reflection instruction** for each tested condition below. The code blocks reproduce the repository text used by the runner. The descriptions and citations outside the blocks are not part of the model input.

| Condition | Tested in |
| --- | --- |
| [B](#b) | Original screening, supplemental screening, and R01 |
| [S1-v1](#s1-v1), [S2](#s2), [S3](#s3), [S4](#s4), [S5](#s5) | Original and supplemental screening |
| [S1-v2](#s1-v2) | R01 only |

**A is omitted because it generates no reflection.** No version in this file has been designated final C.

## How to read these prompts

All six variants keep B’s original instruction text and append one paragraph. Each code block below includes that shared opening so it can be read or copied on its own. In the experiment, after the fixed instruction, the runner kept the same two upstream reflection examples, the current failed interaction, prior reflection text if present, and the final `New plan:` cue. That added text varies by task and attempt. It is not a second student-designed prompt.

Each section links to one actual first-reflection request. Jump to the cited physical line in the JSONL file and look at the `prompt` field for the **full request**, including the examples and trajectory. The B and S1–S5 examples come from the same matched supplemental task. The S1-v2 example comes from the R01 run and was checked against B within that run, not against the supplemental task.

[Seven-arm configuration](../../../configs/seven_arm.json) · [Supplemental configuration](../../../../nlp-p3-supplementary-4053/experiments/supplementary_4053/protocol.json) · [R01 configuration](../../../configs/r01.json) · [Reflection prompt assembly](../../../src/reflection/instructions.py) · [Analysis report](P3-progress-report.md)

## B

Original Reflexion. Ask for a concise new plan based on the failed attempt.

[Source instruction](../../../prompts/reflection_candidates/b_original_instruction.txt) · [Full logged request, line 314](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `056f6193227416b9ac188daf677b559e17dff5757af57236c968f4608f468723`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".
```

## S1-v1

Observation fidelity. Distinguish seeing, taking, and changing an object’s state, and support key factual claims with feedback. This was tested under the run label S1, despite the source filename ending in .draft.txt.

[Source instruction](../../../prompts/reflection_candidates/s1_observation_v1.draft.txt) · [Full logged request, line 709](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `d9cd053bf0113dbfad2c0ebdd735cf57a2d65e6829d62060e5405c2efaa3d4e3`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".

Check factual claims against feedback from the latest attempt. Distinguish seeing an object, taking it, and successfully changing its state. Support the key factual claim behind your correction with one short excerpt from that attempt. A planned action or an earlier reflection is not evidence that an action succeeded. If the feedback is insufficient, state what remains unknown. Use these facts to correct the retry plan without retelling the environment.
```

## S2

Failure diagnosis. Locate the failed step and identify a missing prerequisite only when supported.

[Source instruction](../../../prompts/reflection_candidates/s2_diagnosis_v1.draft.txt) · [Full logged request, line 1011](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `ca54a7e18ce724bae225c7daf768a1249cea6b0c791845f7ab0d15e7a0871018`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".

Identify the main failed action or omitted required step and its observed outcome. Check which prerequisite was missing or unconfirmed at that point, using the history rather than assuming a cause. Separate what the feedback establishes from a possible explanation. If the cause cannot be determined, say so. Give the concrete correction needed before retrying that step; if the step was never attempted, explain what must be done to reach and complete it.
```

## S3

Updating advice. Revise earlier advice when more recent observations contradict it.

[Source instruction](../../../prompts/reflection_candidates/s3_update_v1.draft.txt) · [Full logged request, line 1370](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `95db520bb6fdaad13036fac7a1f2d7c8152c723ccf7adb05ba3a52e9d4c5605f`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".

When past plans are provided, compare their advice with the latest attempt. Keep advice that remains supported, explicitly correct advice contradicted by new feedback, and add only newly needed guidance. Identify the relevant new evidence behind any revision. If no relevant evidence changed, do not invent a change. Make the revised retry plan self-contained so that it clearly supersedes any mistaken earlier advice. If no past plan is provided, write the initial retry plan from the failed attempt.
```

## S4

Remaining goals. Identify what was still missing and plan the steps required after reset.

[Source instruction](../../../prompts/reflection_candidates/s4_remaining_goals_v1.draft.txt) · [Full logged request, line 1777](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `4efb22cfdbd80a71a684158bf2f62908487bc52e395d52f0eb7b04f770ab36fe`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".

Use the task description to check the required object, state, quantity, and destination, where applicable. Identify which required conditions lacked confirmed completion at the end of the last attempt. Give an ordered retry plan that covers those gaps and the prerequisites that must be repeated after reset. Preserve required counts and distinguish different objects when more than one is needed. Do not treat seeing, taking, or processing one object as completion of the whole task. Do not invent unknown object locations.
```

## S5

Information density. Remove repeated or unhelpful suggestions while keeping details that affect the next action.

[Source instruction](../../../prompts/reflection_candidates/s5_density_v1.draft.txt) · [Full logged request, line 2160](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `c1161f1dc3853e168b5b24a6f6c8acbdb464e204491f223f15338bed5e4f3216`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".

Put the actionable correction first. State each fact or instruction once. Omit unrelated objects, repeated alternatives, and generic promises to try again. Keep the details needed to execute the retry plan, including required quantities, ordering, and prerequisites. Compress repeated wording rather than deleting necessary steps. Stop when the plan is complete instead of continuing to repeat it.
```

## S1-v2

S1 revision. Start with one observed object ID and original pickup location, then say how to retrieve it after reset. This was tested in R01 as S1v2.

[Source instruction](../../../prompts/reflection_candidates/s1_observation_v2.txt) · [Full logged request, line 101](../../../logs/r01-20261127-s4052-t1/trace.jsonl)

Registered SHA-256 (UTF-8 with LF newlines) `fb21343a5064bbf6f728bbfbcbb195f4bb8ed6b020eb1b5f9ca9da003f6d4dcc`

```text
You will be given the history of a past experience in which you were placed in an environment and given a task to complete. You were unsuccessful in completing the task. Do not summarize your environment, but rather think about the strategy and path you took to attempt to complete the task. Devise a concise, new plan of action that accounts for your mistake with reference to specific actions that you should have taken. For example, if you tried A and B but forgot C, then devise a plan to achieve C with environment-specific actions. You will need this later when you are solving the same task. Give your plan after "Plan".

Start your retry plan with one fact about where to get a required object. If the last attempt showed or picked up a suitable object, copy its exact object name, number, and source location from the environment's reply. Use that fact to specify where to go after reset and which object to take there. Choose a source the environment confirmed before you moved the object. If its source is unknown, say so and name one place to inspect before trying to take anything.
```
