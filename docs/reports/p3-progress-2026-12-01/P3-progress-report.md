# P3 progress report · ALFWorld reflection

**1 December 2026 · Historical review. Updated 3 December 2026 with completed local development runs.** The school screening and R01 remain historical evidence. The latest update adds the local S1-v3 reference and the R03/R04 iterations. Updating the report did not run a new experiment.

## Current finding

**R04 beat both baselines by one task at each of the two preregistered local development seeds.** It kept the R03 instruction word for word and moved it after the failure trace, immediately before `New plan:`. R03 did not clear the threshold. R04 did, so iteration stopped after two of the three allowed rounds. [Local iteration report](../../../../nlp-p3-dev-local-iter/docs/reports/P3-local-iteration-final-2026-12-03.md) · [Independent R04 audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R04-result.json)

**The earlier transfer problem is still open.** S5 was ahead of B at both original school seeds but fell behind both controls on the supplemental tasks. S1-v2 won at one school seed and lost at the other. R04 was not run on the supplemental block or the 30 course held-out tasks. This is development evidence, not a final A/B/C result. [Course brief, pp. 7–12](../../../../../../AIAA4051_26Fall_Final_Research_Projects.pdf)

## 1. How the five directions came from the traces

A retries without reflection. B uses the original Reflexion instruction. Each S variant keeps B's agent and changes only the reflection instructions. The five directions were motivated by cases, not discovered by ranking their final scores.

| Direction | Failure in the baseline traces | What the new instruction was meant to change | Motivation (hypothesis) |
|---|---|---| --- |
| **S1 · Factual grounding** | An agent picked up a CD, then wrote that it had not found it. | Keep facts tied to logged observation and distinguish seeing, taking, and changing an object's state. | An observed pickup location can save search actions after reset. Carrying over an unsupported location can instead send the retry to the wrong place. |
| **S2 · Failure diagnosis** | A butter-knife cleaning command got no effect, but the reflection described the agent as repeatedly cleaning the sink itself. | Identify the failed step and the missing prerequisite when the trace supports it. | If the retry fixes the missing prerequisite, it can make progress. If it fixes the wrong problem, it may repeat the same failure. |
| **S3 · Update with new evidence** | A later reflection repeated an old diagnosis after the agent had made new progress. | Revise earlier advice when the latest attempt contradicts it. | New evidence should change the next plan when it contradicts earlier advice. Otherwise the agent can keep acting on an explanation it has already disproved. |
| **S4 · Remaining goals** | The task required two spatulas, but a plan reduced it to finding and placing one. | Preserve the remaining steps and quantities in the next plan. | The environment checks the whole goal, not partial progress. Making remaining steps and quantities explicit may prevent a retry from stopping after only one item. |
| **S5 · Information density** | The reflection repeated search suggestions without adding a useful action. | Keep the action-relevant information and remove repetition. | Repetition can consume the fixed reflection budget without adding a useful step. Removing it may leave more room for information that changes the next action. |

The original taxonomy was informed by ten B reflections across six initially failed M1 tasks. It explains why these directions were worth trying. It does not show how prevalent each category is, and several categories can apply to the same reflection. [Error taxonomy](../../experiments/reflection-error-taxonomy.md) · [Prompt drafts and worked examples](../S1-S5-prompt-drafts.md)

## 2. Can the experiments go in one table?

**Yes, as separate blocks.** Compare A, B, and a candidate directly when the task set, seed, and runtime match. The school runs used A30 MIG and the local runs used RTX 5060 Laptop GPU with Vulkan. The supplemental round also changed both the tasks and the seed. Do not pool those scores or attribute the difference to the seed alone. Pilots and Anchor used different setups or were workflow checks.

**Shared setup.** The controlled rounds used the ALFWorld household simulator, Qwen2.5-1.5B-Instruct, an 8,192-token context window, and action and reflection output limits of 128 and 256 tokens. Tasks reset on retry, with up to three attempts and 30 environment actions per attempt. A retried without reflection. B used the original Reflexion prompt. R03 and R04 kept the action policy and reflection template content fixed, and compared where the same candidate instruction was placed. [Historical school comparison audit](comparison-audit.md) · [Local placement and control audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R04-R03-placement-audit.json)

## 3. What the comparisons showed

**School task success within three attempts.** The columns are separate blocks. A dash means the condition was not run in that round.

| Condition | Original 4051 | Original 4052 | Supplemental 4053 | R01 4051 | R01 4052 |
|---|---:|---:|---:|---:|---:|
| A | 5/10 | 4/10 | 8/20 | 5/10 | 4/10 |
| B | 6/10 | 5/10 | 7/20 | 6/10 | 5/10 |
| S1-v1 | 6/10 | 7/10 | 5/20 | — | — |
| S2 | 8/10 | 5/10 | 3/20 | — | — |
| S3 | 6/10 | 5/10 | 4/20 | — | — |
| S4 | 4/10 | 7/10 | 4/20 | — | — |
| S5 | 7/10 | 7/10 | 5/20 | — | — |
| S1-v2 | — | — | — | 4/10 | 8/10 |

- **B did not consistently beat A.** B added one success per seed on the original tasks, but A finished ahead on the supplemental set. This does not establish that reflection generally helps or hurts.
- **S5 led the original screening, but the win did not transfer to the supplemental setting.** It gained one and two tasks over B at the original seeds, then finished two behind B and three behind A at 4053. Its backend inference time fell by 8.2% versus B in that supplemental run, but its reflection lengths did not fall. Lower total inference time is not evidence that the design made the reflections shorter.
- **S1-v2 reversed across seeds.** It was −1 vs. A and −2 vs. B at 4051; +4 vs. A and +3 vs. B at 4052. Relative to B, 4051 had one v2-only win and three B-only wins; 4052 had three v2-only wins and no B-only win. A raw average would hide this reversal. See the [paired audit](comparison-audit.md) for wins, losses, recovery denominators, and costs.

### Local development results

| Condition | Original ten tasks, seed 4051 | Original ten tasks, seed 4052 |
|---|---:|---:|
| A | 6/10 | 4/10 |
| B | 6/10 | 4/10 |
| S1-v3, earlier local reference | 5/10 | 4/10 |
| R03, short retry instruction before the trace | 5/10 | 4/10 |
| R04, same instruction just before `New plan:` | **7/10** | **5/10** |

R03 and R04 each completed 60 cells, with all 20 task–seed triplets matching on the first attempt in each round. The three arms first solved 4/10 at 4051 and 2/10 at 4052. R04 recovered 3/6 and 3/8 of those initial failures, compared with 2/6 and 2/8 for each control. The added wins came on retries. The two seeds repeat the same ten tasks, so they are not 20 independent tasks. [S1-v3 local reference](../../../../nlp-p3-dev-r02-local/docs/reports/R02-local-full-result-2026-12-03.md) · [R03 independent audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R03-result.json) · [R04 independent audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R04-result.json)

## 4. What we measured in the earlier school traces

We did not treat every action or retry as a new sample. The run-level audit uses all available matched results. The trace-level checks use short matches around **observation → reflection → relevant retry action → outcome**. The 33 original-plus-supplemental B first failures are task–seed observations covering 26 distinct tasks. They define the review pool; we manually coded only the labelled, direction-specific subsets reported below. Eligibility is defined separately for each direction so, for example, a task where the location was never observed is not a failed source-copy trial.

| Direction | Best-supported check so far | What it does and does not show |
|---|---|---|
| **S1** | In R01's nine prelabelled source-visible pairs, B stated the source strictly correctly **1/9**, versus **0/9** for each of the two versions, S1-v1 and S1-v2. Correct first pickup in attempt 2 was **2/9** for B, **5/9** for v1, and **3/9** for v2. | The writing and action metrics can move in different directions. Two v2-only correct pickups versus B did not follow an accurately stated source. |
| **S2** | Two supplemental cleaning cases showed a failed clean command before verified pickup. Explicitly diagnosing missing possession was **0/2 B and 0/2 S2**; proposing pickup before cleaning, a weaker criterion, was **2/2 B and 1/2 S2**. | A narrowly defined, retrospective check. It is not the prevalence of bad diagnoses across all tasks or proof of a unique failure cause. |
| **S3** | Exact repeat among supplemental cases with two reflections was **11/15 B** and **12/17 S3**. | The denominators differ because getting to a second reflection depends on earlier behavior. A repeat is not automatically wrong, so this is a descriptive warning, not a matched estimate of improvement. |
| **S4** | Among five matched pairings in the two-object task family, explicit two-instance plans were **1/5 B and 2/5 S4**. Actual task success was **2/5 B and 0/5 S4** in that cohort. | Explicit quantity can improve without the retry completing the goal. Narrow retrospective check, not a global S4 rate. |
| **S5** | **34/34 S5** and **33/33 B** supplemental reflections hit the same 256-token cap. | No evidence of shorter outputs in this round. A token cap is not itself a measure of actionable information or factual quality. |

[Reflection metrics and denominators](reflection-metrics.md) · [New targeted S2/S4 labels and raw line references](targeted-trace-checks.md) · [Contrasting raw-trace cases](trace-cases.md)

## 5. Why S1 was the most useful path to investigate

S1 wasn't selected because it had the highest score. It was selected because its prediction was testable in the trace. If an initial attempt revealed the required object and its source, a reviewer could check whether the reflection retained that fact and whether the retry used it. S2 can have several plausible causes for one failed command; S3 needs an additional failed attempt; S4 and S5 can change broad aspects of the plan that are harder to tie to one next action.

The traces give us three distinct patterns:

- In a **supplemental butter-knife case**, S1-v1 preserved a route to the correct knife that it had already seen. The retry executed the pickup, cleaning, and placement and won. This is consistent with the intended behavior, not evidence that it worked reliably.
- In an **R01 soap case**, B stated the correct location and action sequence, but its second attempt did not take the soap. Writing down a usable plan did not ensure it was followed.
- In an **R01 CD case**, S1-v2 actively suggested the wrong area, yet the retry collected the CD from the correct drawer and won. Success did not validate the reflection.

The strongest conclusion from those school cases is that **correct text, a corrected action, and task success are three different outcomes**. The earlier experiments compared whole prompt variants and did not isolate each clause. Neither a selected success case nor the fraction of inaccurate reflections can tell us what share of wins was caused by an instruction. [R01 decision and review](../R01-card.md) · [R01 independent evidence](../R01-independent-review.md) · [Case appendix](trace-cases.md)

## 6. What changed between R03 and R04

**R03 tested a short plan that encourages switching actions after a no-effect response.** S1-v3's source binding was mostly inaccurate, and on the second attempts of 14 shared local initial failures it produced 89 excess no-effect repeats, compared with B's 9. R03 brought that count down to 54 but still did not match B. Its 14 first reflections all reached the 256-token output cap, and the retry sometimes kept repeating a command even when the reflection said to change actions. Adding a short instruction did not reliably produce a short or followed plan. [S1-v3 local reference](../../../../nlp-p3-dev-r02-local/docs/reports/R02-local-full-result-2026-12-03.md) · [R03 analysis](../../../../nlp-p3-dev-local-iter/docs/reports/R03-local-result.md) · [R03 raw trajectory](../../../../nlp-p3-dev-local-iter/logs/r03-short-retry-switch-local-20261203-025802-896889/run/trace.jsonl)

**R04 kept the instruction and moved it closer to generation.** The same English text appeared once, immediately after the failure trace and before the original `New plan:` cue. An independent check inverted the move for all 14 paired first reflections and recovered the R03 requests byte for byte. Examples, trace, memory text, and instruction wording were unchanged. The new text boundaries yielded one fewer input token per checked request, while the window and output limits stayed fixed. All 8,317 A/B events matched across rounds after removing timing fields. That supports attributing the observed score change in these blocks to the implemented layout change, but does not identify an attention or compliance mechanism. [Candidate text](../../../../nlp-p3-dev-local-iter/prompts/reflection_candidates/s_local_short_retry_switch.txt) · [Paired prompt and control audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R04-R03-placement-audit.json)

| Second-attempt behavior on 14 shared initial failures | B | R03 | R04 |
|---|---:|---:|---:|
| Task–seed pairs with a repeated no-effect command | 2/14 | 7/14 | 7/14 |
| Repeats of a no-effect command, excluding its first occurrence in that attempt | 9 | 54 | 46 |
| Adjacent environment actions with the same command, unchanged state, and two no-effect replies | 3 | 19 | 2 |

**The reduction in severe looping was real but concentrated.** The 17-count net drop in adjacent no-effect repeats came from the 4051 butter-knife case. The 4052 strict count stayed at 2 and its broader repeat count rose from 27 to 39. R04 also had fewer second-attempt actions overall than R03, 318 versus 403, so fewer raw repeats do not establish a lower tendency to repeat across tasks. R04 still hit 256 tokens in all 14 first reflections. The first reflections did not get shorter, and the measured reduction in loops cannot explain both seed gains on its own. [R03 mechanism audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R03-result.json) · [R04 mechanism audit](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-audit/R04-result.json) · [Raw traces](../../../../nlp-p3-dev-local-iter/logs/r04-near-plan-local-20261203-033521-152831/run/trace.jsonl)

- **4051 butter knife — an incorrect reflection need not prevent recovery.** R03 said to switch actions but kept navigating to the same counter. R04 still suggested the wrong counter. After a pickup failed, the agent switched to the correct counter, took the knife, cleaned it, and completed the task. The visible improvement was in responding to feedback, not in the accuracy of the suggested source. [R03 trace](../../../../nlp-p3-dev-local-iter/logs/r03-short-retry-switch-local-20261203-025802-896889/run/trace.jsonl) · [R04 trace](../../../../nlp-p3-dev-local-iter/logs/r04-near-plan-local-20261203-033521-152831/run/trace.jsonl)
- **4052 butter knife — the same task moved in the opposite direction.** R03 found and cleaned the knife on its third attempt. R04 wrote a specific plan but searched an empty drawer and failed. The 4052 net improvement over R03 came from successes on the knife-placement and soap-cleaning tasks, offset by losing this butter-knife task. This is evidence of different retry routes, not a general improvement in following the plan or locating objects. [R03 and R04 paired scores](../../../../nlp-p3-dev-local-iter/docs/reports/P3-local-iteration-final-2026-12-03.md) · [R03 trace](../../../../nlp-p3-dev-local-iter/logs/r03-short-retry-switch-local-20261203-025802-896889/run/trace.jsonl) · [R04 trace](../../../../nlp-p3-dev-local-iter/logs/r04-near-plan-local-20261203-033521-152831/run/trace.jsonl)

## 7. Current status and next decision

- **Local development gate met.** R04 gained at least one task within three attempts over **each** of A and B in **both** preregistered local task-set × seed blocks. Each margin was one task. Iteration stopped at R04 after two of the three allowed rounds, and R05 was not started. [Stop record](../../../../nlp-p3-dev-local-iter/docs/reports/local-iteration-stop.json)
- **Reportable now.** R04 is the lead local development candidate. The result supports a prompt-layout effect on outcomes in this comparison. It does not establish an attention explanation, a model-capacity ceiling, a general improvement in reflection accuracy, or transfer to new tasks.
- **Still untested.** R04 on the supplemental set, the school GPU, and the 30 course held-out tasks. The final C evaluation still needs a separate freeze and matched runtime. Hold-out results must not be used to rewrite or reselect C. School A30 MIG allocations, backend inference time, and billed hours are different quantities. [Local closeout and scope](../../../../nlp-p3-dev-local-iter/docs/reports/P3-local-iteration-final-2026-12-03.md)
