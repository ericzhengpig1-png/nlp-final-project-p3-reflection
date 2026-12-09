# Trace cases: what the reflection said and what the retry did

These eight cases come from completed ALFWorld development runs. They were selected to contrast mechanisms, not to estimate their prevalence. Three cases reuse the same ladle task under different conditions. A retry resets the environment, so a pickup or state change in the failed attempt is evidence for planning, not progress retained in the retry. A matching plan and action establish alignment, not that the reflection caused the action or the win.

**Reading the evidence.** `L` denotes a one-based physical line in the linked `trace.jsonl`. Evidence lines precede the reflection unless explicitly marked as retry events. Pickups, changes of state, and wins are credited only when confirmed by environment feedback or `attempt_end`.

## 1. S1-v1 — a grounded pickup plan was eventually enacted

Supplementary development, seed 4053, task 0, clean a butterknife and put it in a drawer, attempt 2 → 3. [Raw trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t0/trace.jsonl)

- **Failure.** Attempt 2 saw `butterknife 2` on `countertop 1` (L727), went to `countertop 2` (L730), and then tried `take butterknife 2 from countertop 1` from there. The command did nothing (L736), and the attempt hit the 30-action cap (L839).
- **Reflection.** L842 says to take `butterknife 2` from `countertop 1`, clean it with `sinkbasin 1`, and put it in `drawer 1`. The source was already observed, and the actionable chain is correct. The same chain appeared in L711 before the failed attempt 2, and both texts also give repetitive search advice.
- **Retry.** Attempt 3 approached `countertop 1` and immediately took the knife (L858/L864), then cleaned and placed it (L870/L879). It won in nine environment actions (L880). This is a concrete correction of pickup behavior aligned with the plan, which did not itself spell out the navigation prerequisite.

## 2. S1-v2 — the retry won although the source account was wrong

R01, seed 4052, task 8, look at a CD under the desk lamp, attempt 1 → 2. [Raw trace](../../../logs/r01-20261127-s4052-t8/trace.jsonl)

- **Failure.** The agent saw `cd 2` and `cd 3` in `drawer 5` (L598), picked up `cd 2` there (L604), and saw `desklamp 1` on `desk 1` (L607). It later tried the lamp unsuccessfully (L652/L661/L670) and hit the action cap (L671).
- **Reflection.** L674 says it was “unable to find a cd in the drawers and garbagecan” and proposes looking in `dresser 1` first. The recorded pickup directly contradicts that account. Using the lamp remained appropriate.
- **Retry.** The agent did not visit `dresser 1`. It took `cd 2` from `drawer 5` again, went to `desk 1`, and turned on `desklamp 1` (L711/L714/L717), winning at L718. The win validates the executed sequence, not the reflection's source claim.

## 3. S2 — the diagnosis blamed the sink instead of a missing pickup

Supplementary development, seed 4053, task 12, clean a ladle and put it on the dining table, attempt 1 → 2. [Raw trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t12/trace.jsonl)

- **Failure.** The agent reached `sinkbasin 1` (L1984) and tried to clean `ladle 1` without having taken it (L1987, `Nothing happens.`). It later saw the ladle on `diningtable 1` (L2077), but attempted placement without taking it (L2080). Attempt 1 failed (L2108).
- **Reflection.** L2111 says the task failed because it was “unable to find a sinkbasin” and calls for finding one first. That conflicts with the arrival observation and misses the pickup prerequisite.
- **Retry.** The agent reached `sinkbasin 1` again (L2115), then tried more sink locations, including `sinkbasin 2` (L2133, `Nothing happens.`). It never attempted to take the ladle on this retry and reached the policy-turn cap (L2260). The same task was solvable using the observed table and basin, as shown by B's take → clean → put sequence (L1513/L1522/L1537, win L1538).

## 4. S3 — new observations did not displace the old diagnosis

Supplementary development, seed 4053, task 12, clean a ladle and put it on the dining table, attempt 2 → 3. [Raw trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t12/trace.jsonl)

- **Failure and new evidence.** The first reflection blamed the “lack of sinkbasin 12” (L2545). Attempt 2 then reached `sinkbasin 1` (L2549) but hit the action cap (L2640). The task did not require basin 12.
- **Reflection.** L2643 repeats L2545 verbatim. The attempt-3 reset lists both identical texts in memory (L2644). The new observation had not displaced the old diagnosis in the stored reflections.
- **Retry.** The agent reached `sinkbasin 1` (L2647), tried other numbered basins anyway (e.g., L2662/L2674, `Nothing happens.`), and failed at the policy-turn cap (L2792). The repeated note is evidence of a failed update, not an isolated test of memory's contribution.

## 5. S4 — the reflection lost track of both quantity and placement

Supplementary development, seed 4053, task 17, put two soapbars in the garbagecan, attempt 2 → 3. [Raw trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t17/trace.jsonl)

- **Failure.** The agent saw two soapbars (`2` and `3`) on `countertop 1` (L234), picked up `soapbar 3` (L243), and tried to deposit it without approaching `garbagecan 1` (L249, `Nothing happens.`). The second pickup attempt also failed (L261). No deposit succeeded before the action cap (L349).
- **Reflection.** L352 repeats L230 verbatim, opening with failure to find and take `soapbar 1` from `sinkbasin 1`. It does not identify the two observed bars as a usable pair or specify approaching the destination before each deposit.
- **Retry.** Attempt 3 took `soapbar 1` from the sink (L368), but again tried to put it in the garbagecan without first approaching it (L389, `Nothing happens.`), and failed (L453). B shows an operational sequence in the same task: approach the garbagecan, deposit one bar, and repeat for a distinct second bar (L729–L757).

## 6. S5 — repetitive text named unsupported targets that the retry used

Supplementary development, seed 4053, task 12, clean a ladle and put it on the dining table, attempt 2 → 3. [Raw trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t12/trace.jsonl)

- **Failure.** The reset listed `sinkbasin 1` and no other basin (L523). The agent reached it (L532) but failed to take a ladle from it (L538) and ultimately hit the action cap (L632).
- **Reflection.** The stored text (L635, model response L634) says it “couldn't find a sinkbasin” and repeatedly proposes `sinkbasin 28 and 29`. The response hit the 256-output-token cap, and those numbered targets had no support in the observations.
- **Retry.** Among the 30 actions, 19 targeted basins 28 or 29, and every one returned `Nothing happens.` (examples L669/L672/L675, final such action L756). The retry failed (L757). Attempt 2 already issued commands targeting those IDs, so the text is consistent with persistence of the error, not evidence that it introduced it.

## 7. S5 — a win did not mean the note became denser

Supplementary development, seed 4053, task 4, put a spraybottle in a cabinet, attempt 2 → 3. [Raw trace](../../../../nlp-p3-supplementary-4053/logs/supplementary-dev-4053-20261123-s4053-t4/trace.jsonl)

- **Failure.** Attempt 2 saw `spraybottle 3` on `toilet 1` (L876), did not pick it up, and hit the action cap (L925).
- **Reflection.** L928 is identical to L824. It says it was unable to find a spraybottle and gives a broad search list that includes `toilet 1` without identifying `spraybottle 3` there. Both responses hit the 256-output-token limit (L823/L927).
- **Retry.** The agent saw the bottle at `toilet 1` again, took it, returned to `cabinet 1`, and placed it (L980/L983/L986/L989, win L990). The broad plan mentioned the winning location, but the note still omitted the available source fact and duplicated the earlier text.

## 8. B control — correct actionable advice was not followed on the next retry

R01, seed 4051, task 4, put a clean soapbar in the toilet, attempt 1 → 2. [Raw trace](../../../logs/r01-20261127-s4051-t4/trace.jsonl)

- **Failure.** Attempt 1 observed `soapbar 3` on `countertop 1` (L15), took and cleaned it with `sinkbasin 1` (L93/L99), then tried to place it without returning to `toilet 1` (L102, `Nothing happens.`). It failed at L118.
- **Reflection.** L121 explicitly says to take `soapbar 3` from `countertop 1`, clean it with `sinkbasin 1`, and put it in `toilet 1`. That source and chain are correct. The full paragraph also proposes redundant sink searches and does not explicitly say to approach the toilet.
- **Retry.** Attempt 2 reached the sink first (L131) and never issued any soapbar pickup command. It instead tried to clean `soapbar 1`, repeatedly without effect (e.g., L146/L164), and failed (L252). Attempt 3 did execute the correct take → clean → place subsequence (L271/L280/L289, win L290). The correct action was available in the text before attempt 2 and still went unused in that retry.

Campaign context and wider counts are in the [supplementary development report](../../../../nlp-p3-supplementary-4053/docs/reports/school-priority-launch-2026-11-23.md), [R01 results](../R01-result.md), and [independent R01 review](../R01-independent-review.md).
