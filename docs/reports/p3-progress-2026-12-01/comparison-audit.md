# P3 comparison audit

**Status as of 2026-12-01.** The three development campaigns support matched comparisons within their respective task–seed blocks. The original and supplemental campaigns do not separately identify a seed effect or a task-set effect because both changed. None used the 30 registered held-out tasks. This audit used existing records and did not run a model.

## Audit method and variable control

The independent comparison audit joined the merged records on `(task_id, seed, condition)`, then paired conditions by `(task_id, seed)`. A task succeeded if any of its three allowed attempts succeeded. Recovery is success after a first-attempt failure. A win means only the row condition succeeded, a loss means only its comparator succeeded, and a tie includes both succeeding or both failing. Net wins are wins minus losses.

| Campaign | Task–seed blocks and arms | What the local records verify |
| --- | --- | --- |
| Original screening | 10 tasks × 4051 and 4052 × A/B/S1-v1/S2/S3/S4/S5 | 140/140 unique condition records. In 20/20 task–seed groups, the first-attempt fingerprint and outcome match across all seven conditions. The merge reports that 40 extra A/B records were checked across two cohorts before deduplication. S1/S4 ran in cohort 1 and S2/S3/S5 in cohort 2. |
| Supplemental screening | 20 new development tasks × 4053 × the same seven arms | 140/140 unique condition records and 20/20 matched first-attempt groups. The completion audit links 20 valid batches. The original interrupted batch was replaced, not counted twice. |
| R01 | Original 10 tasks × 4051 and 4052 × A/B/S1-v2 | 60/60 unique condition records and 20/20 matched first-attempt groups. All 40 current A/B records match their original counterparts in first-attempt fingerprint and full attempt-outcome array. The archived independent review additionally compared full A/B traces excluding timing and verified the matched historical S1-v1 comparison. |

All 340 merged attempt arrays have one to three Boolean results, end at the first success or at three failures, and show no attempt after success. All 60 task–seed groups have complete condition coverage and the records flagged the first-attempt check as passing. The original and R01 task IDs match the ten-task development registry, the supplemental IDs do not overlap with those ten, and none overlaps the held-out registry. The 340 records are not independent tasks. A matching first-attempt fingerprint does not require later behavior to match. Later divergence is what the reflection-prompt intervention tests.

The comparisons keep the runner, environment, Qwen2.5-1.5B-Instruct Q4_K_M, raw-completion inference, action prompt and examples, decoding, retry limits, and seed schedule fixed within each block. A generates and stores no reflection. B and the S variants share the reflection and memory machinery and use different reflection instructions. The original first-cohort, supplemental and R01 manifests share the baseline config and runtime hashes and the same A30 model/driver entry, even though the experiment commit IDs differ. Bounds were 8,192 context tokens, 128 action-output tokens, 256 reflection-output tokens, three attempts per task, 30 environment actions and 49 policy turns per attempt. Actual inference time, action counts and output lengths are outcomes.

[Pinned config](../../../configs/baseline.json) · [Task registry](../../../configs/task_registry.json) · [Original first-cohort manifest](../../../../nlp-final-project-p3-reflection/logs/priority-s1s4-20261123-merged/manifest.json) · [Original merge and repeat checks](../../../../nlp-final-project-p3-reflection/logs/development-seven-arm-20261123/comparison.json) · [Supplemental manifest](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-merged/manifest.json) · [Supplemental completion audit](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-merged/completion-audit.json) · [R01 manifest](../../../logs/r01-merged/manifest.json) · [R01 independent review](../R01-independent-review.md)

## Recomputed paired outcomes

Each result cell shows **success by attempt 3**, then **recovery after first failure**. Comparison columns show **wins/losses/ties (net wins)**. First outcomes were shared within each task–seed block, so recovery denominators are the same for every condition in that block. The project target is net **at least +1 against A and +1 against B separately in each declared block**. This is a practical screening rule, not a statistical significance test.

### Original development screening

First-attempt success was **2/10** at 4051 and **3/10** at 4052 in every arm.

| Condition | 4051 success · recovery | 4051 vs A | 4051 vs B | 4052 success · recovery | 4052 vs A | 4052 vs B |
| --- | --- | --- | --- | --- | --- | --- |
| A | 5/10 · 3/8 | — | 2/3/5 (−1) | 4/10 · 1/7 | — | 1/2/7 (−1) |
| B | 6/10 · 4/8 | 3/2/5 (+1) | — | 5/10 · 2/7 | 2/1/7 (+1) | — |
| S1-v1 | 6/10 · 4/8 | 3/2/5 (+1) | 2/2/6 (0) | 7/10 · 4/7 | 3/0/7 (+3) | 2/0/8 (+2) |
| S2 | 8/10 · 6/8 | 4/1/5 (+3) | 3/1/6 (+2) | 5/10 · 2/7 | 2/1/7 (+1) | 1/1/8 (0) |
| S3 | 6/10 · 4/8 | 2/1/7 (+1) | 1/1/8 (0) | 5/10 · 2/7 | 2/1/7 (+1) | 1/1/8 (0) |
| S4 | 4/10 · 2/8 | 1/2/7 (−1) | 1/3/6 (−2) | 7/10 · 4/7 | 4/1/5 (+3) | 2/0/8 (+2) |
| S5 | 7/10 · 5/8 | 3/1/6 (+2) | 4/3/3 (+1) | 7/10 · 4/7 | 3/0/7 (+3) | 2/0/8 (+2) |

S5 is the only candidate clearing both margins in both original blocks. Its +1 net over B at 4051 consists of four wins and three losses. S1-v1's 4051 tie against B conceals two wins and two losses. A net tie need not mean identical behavior. [Original merged task records](../../../../nlp-final-project-p3-reflection/logs/development-seven-arm-20261123/task_results.jsonl)

### Supplemental development screening

First-attempt success was **2/20** in every arm.

| Condition | 4053 success · recovery | 4053 vs A | 4053 vs B |
| --- | --- | --- | --- |
| A | 8/20 · 6/18 | — | 4/3/13 (+1) |
| B | 7/20 · 5/18 | 3/4/13 (−1) | — |
| S1-v1 | 5/20 · 3/18 | 1/4/15 (−3) | 2/4/14 (−2) |
| S2 | 3/20 · 1/18 | 1/6/13 (−5) | 0/4/16 (−4) |
| S3 | 4/20 · 2/18 | 1/5/14 (−4) | 0/3/17 (−3) |
| S4 | 4/20 · 2/18 | 2/6/12 (−4) | 0/3/17 (−3) |
| S5 | 5/20 · 3/18 | 1/4/15 (−3) | 1/3/16 (−2) |

All five fell below both baselines in this block. S1 and S5 still have individual wins against B. This is a result for the new task–seed block, not evidence that seed 4053 caused the losses or that the prompts fail universally. [Supplemental merged task records](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-merged/task_results.jsonl)

### R01 revision comparison

First-attempt success was again **2/10** and **3/10** at 4051 and 4052, respectively. Historical S1-v1 is not a fourth arm in the actual R01 rerun.

| Condition | 4051 success · recovery | 4051 vs A | 4051 vs B | 4052 success · recovery | 4052 vs A | 4052 vs B |
| --- | --- | --- | --- | --- | --- | --- |
| A | 5/10 · 3/8 | — | 2/3/5 (−1) | 4/10 · 1/7 | — | 1/2/7 (−1) |
| B | 6/10 · 4/8 | 3/2/5 (+1) | — | 5/10 · 2/7 | 2/1/7 (+1) | — |
| S1-v2 | 4/10 · 2/8 | 2/3/5 (−1) | 1/3/6 (−2) | 8/10 · 5/7 | 4/0/6 (+4) | 3/0/7 (+3) |

Against matched historical S1-v1, S1-v2 was **0/2/8 (−2)** at 4051 and **1/0/9 (+1)** at 4052. It clears both A/B margins only at 4052 and did not meet the predeclared R01 two-seed B gate. The seed reversal is observed, but is not a general estimate of seed effects.

The nine task–seed pairs with confirmed pickup-source evidence had strict source accuracy **1/9 for B, 0/9 for S1-v1 and 0/9 for S1-v2**. They represent eight distinct tasks. Correct first pickup on the next attempt was **2/9, 5/9 and 3/9**, respectively. Neither of the two new correct pickups under v2 versus B followed a reflection that stated the correct source. These observations separate whole-prompt task outcomes from evidence for a specific reasoning mechanism. [R01 merged task records](../../../logs/r01-merged/task_results.jsonl) · [R01 factuality definitions and timing](../R01-result.md) · [Predeclared eligibility](../R01-eligibility.json)

## Input-token check

Each candidate retains the text of B and appends one paragraph before the unchanged examples and failed trajectory. This is a controlled comparison of **B versus B plus that paragraph**. It is not a length-matched comparison. The same context-window capacity does not mean the requests have the same number of input tokens.

To measure the difference, we paired the **first reflection after a shared first failure** in each valid task–seed run. We verified that the suffix after the fixed instruction, including the failed trajectory, was identical within each comparison. B averaged 2622.8 input tokens in the supplemental pairs and 2600.3 in the R01 pairs.

| Candidate | Block | Matched first failures | Extra input tokens vs. B per request |
| --- | --- | ---: | ---: |
| S1-v1 | Supplemental 4053 | 18 | +81 |
| S2 | Supplemental 4053 | 18 | +85 |
| S3 | Supplemental 4053 | 18 | +93 |
| S4 | Supplemental 4053 | 18 | +93 |
| S5 | Supplemental 4053 | 18 | +70 |
| S1-v2 | R01 4051 and 4052 | 15 | +93 |

The token increase was the same in every checked pair for a given variant. No model response in the checked supplemental or R01 runs logged context truncation, so the added instruction did not displace any logged task evidence. The added **wording, length, and placement** are nevertheless part of the tested prompt. The results do not isolate the effect of the idea from the effect of giving the model more words. Later retries can also differ in input length because their action histories and reflection memory have already diverged.

[Exact tested prompts and logged examples](reflection-prompts.md) · [Supplemental run manifest](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-merged/manifest.json) · [R01 run manifest](../../../logs/r01-merged/manifest.json)

## Cost, exceptions and scope

- **Original screening.** There were **180 actual units** including the 40 repeat controls, but only **140** in the deduplicated outcome table. All 180 contribute to the cost. The merge logs **7,435 seconds** of total wrapper time. Candidate timing comparisons use B from the same cohort rather than substituting deduplicated B timing across cohorts. [Original cost and provenance](../../../../nlp-final-project-p3-reflection/logs/development-seven-arm-20261123/report.md)
- **Supplemental screening.** An earlier job timed out after **609 seconds**. Its six completed arms and one partial arm were replaced by the complete seven-arm rerun for the affected task. The six completed behaviors matched the rerun. Valid batches logged **8,258 wrapper seconds**, with **8,867 seconds (147.78 MIG instance-minutes)** including the interruption. An interrupted response may not contribute its final token or inference total. [Supplemental job and cost audit](../../../../nlp-p3-supplementary-4053/docs/reports/school-priority-launch-2026-11-23.md)
- **R01.** The report records **571.39 s A**, **685.34 s B**, and **628.48 s S1-v2** of backend inference, including reflection where applicable. V2 used **56.85 s less** than B, about **8.3%**, without passing the performance gate. Scheduler allocation totaled **2,664 s (44.40 MIG instance-minutes)**, versus **2,645 s** of wrapper time. The quantities are distinct and do not establish billed GPU hours. [R01 costs](../R01-result.md) · [Scheduler job ledger](../../../logs/r01-control/jobs.tsv)
- **Scope.** The school runs used A30 MIG allocations, not the A6000 named by the course brief. The raw-completion pilot used 4051. Later block seeds are reported separately. The chat-template integration pilot, raw-completion pilot, and M1 baseline are development history, not cells in these three comparisons. Anchor used retrieval and changed the action interface, so it is not a prompt-only comparator. [Baseline history](../../../../nlp-final-project-p3-reflection/docs/experiments/baseline.md) · [Anchor exploratory report](../../../../nlp-final-project-p3-reflection/docs/experiments/anchor_attempt1.md)

**Conclusion.** S5 wins both original blocks under the strict margins but loses to both baselines in the supplemental block. S1-v2 wins both margins at 4052 and loses both at 4051. No tested candidate met the target across its relevant observed blocks. These are development findings, not held-out results or a causal ranking of clauses inside the prompts.
