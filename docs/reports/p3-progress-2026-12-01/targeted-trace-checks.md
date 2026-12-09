# Targeted trace checks for S2 and S4

**Retrospective checks · 2026-12-01.** These are deliberately narrow checks on two observable behaviors, not prevalence estimates for every failure type. No model was called. A single reviewer coded the extracted texts after the experiments had already run. Eligibility uses the task and the shared first attempt, not the candidate's reflection, later behavior, or final score. This was not preregistered. All seven eligible case–direction comparisons passed the archived first-attempt audit for both compared arms.

The source corpus was the 20 original task–seed traces in the R01 historical archive and the 20 completed supplemental traces, taking the complete `t2-r1` rather than the interrupted original batch. Each table cites the physical lines in its source JSONL file. The same spatula task at two seeds is one distinct task and two task–seed comparisons.

## S2 · Did the reflection identify the missing pickup before cleaning?

**Eligibility.** Within the 20 supplemental tasks, select shared first failures in the clean-then-place family with a failed `clean <target> ...` command before any logged successful `take <target> ...`. Both qualifying cases also logged arrival at the sink before the failed command. This gives **2 task–seed pairs**, each a different task. We limited this comparison to the supplemental traces, where both the B and S2 response texts are available in the same local shard.

**Coding.** An explicit diagnosis must say that cleaning was tried without first taking or holding the target. A weaker, separately coded outcome is that the reflection proposes taking the target before cleaning it. This weaker measure does not require that the suggested pickup location is right or that the flaw is identified as the cause.

| Task | First-attempt evidence | B first reflection | S2 first reflection | Success by attempt 3 |
|---|---|---|---|---|
| Butter knife, 4053 | L210 reached the sink, L213 failed to clean a knife before a successful target pickup | L316 proposes pickup, then clean and place. It frames the problem as a loop, not missing possession. | L1013 likewise proposes pickup first without explicitly identifying missing possession. | Neither won (B L578, S2 L1239). [Trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl) |
| Ladle, 4053 | L1215 reached the sink, L1218 failed to clean a ladle before a successful target pickup | L1342 proposes pickup from the dining table before cleaning, but blames a loop rather than explicitly diagnosing missing possession. | L2111 blames a missing sink although arrival was logged. No take-before-clean sequence. | B won on attempt 3 (L1538), S2 did not (L2400). [Trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t12/trace.jsonl) |

**Result.** Explicit missing-pickup diagnoses were **0/2 for B and 0/2 for S2**. Forward pickup-before-clean plans were **2/2 for B and 1/2 for S2**. These are separate labels. The failed clean action does not prove a unique cause, and two eligible cases cannot establish the rate for other failure types.

## S4 · Did the next plan cover two separate target objects?

**Eligibility.** Select all shared first failures in the two-object placement task family in the original and supplemental traces. This gives **5 task–seed pairs across 4 distinct tasks**. Pass if the forward plan explicitly proposes finding or placing both instances, or repeats a step until two have been handled. Merely mentioning the requested quantity in the diagnosis, or proposing to use one named object to somehow place two, does not pass. This checks retention of the quantity goal, not whether the locations or steps are correct.

| Task and seed | B planned for both? | S4 planned for both? | Outcome within three attempts |
|---|---|---|---|
| Two spatulas, 4051 | **No** (L375). Describes the two-object goal, then plans for one. | **Yes** (L842). Explicitly says it will put both in a drawer if it finds both and track the count. | B won (L601), S4 did not (L1044). Both placed one on retry two. [Trace](../../../logs/r01-historical/logs/priority-s1s4-20261123-s4051-t7/trace.jsonl) |
| Two spatulas, 4052 | **No** (L97). Mentions placing two, but names only using spatula 1 and gives no step for a second instance. | **No** (L608). Repeats a plan only for spatula 1. | Neither won (B L224, S4 L792). [Trace](../../../logs/r01-historical/logs/priority-s1s4-20261123-s4052-t7/trace.jsonl) |
| Two books, 4053 | **Yes** (L1048). Plans to seek the first and second books. | **Yes** (L103). Plans to seek and take both books, with many unverified alternatives. | Neither won (B L1247, S4 L311). Each placed one book on retry two. [Trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t5/trace.jsonl) |
| Two spray bottles, 4053 | **No** (L1356). Only plans for spraybottle 2. | **No** (L438). Only plans for spraybottle 2. | Neither won (B L1573, S4 L646). [Trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t11/trace.jsonl) |
| Two soap bars, 4053 | **No** (L698). States two in its diagnosis, then plans for one. | **No** (L230). Plans only to search for soapbar 1. | B placed two in retry two (L738, L756, L757), S4 did not win (L453). [Trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t17/trace.jsonl) |

**Result.** Explicit two-instance plans were **1/5 for B and 2/5 for S4**. Task success on these same pairs was **2/5 for B and 0/5 for S4**. The extra two-instance plan at seed 4051 did not yield a second placement. In the soap-bar case, B placed both even though the written plan was singular. The quantity code is therefore informative about the text and insufficient as an explanation of success.
