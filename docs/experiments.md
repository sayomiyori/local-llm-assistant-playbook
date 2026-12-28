# Lab notebook

[Original comparison](#original-comparison) · [Citation checks and empty retrieval](#citation-checks-and-empty-retrieval) · [Offline reproduction](setup.md)

## Original comparison

26 December 2026 UTC

This exploratory run compares four profiles on the same questions. The four profiles ran in sequence on one RTX 3090. No measured case was removed. The baseline uses one active request. See the [parallel comparison](../README.md) for three active requests.

| Profile | Context | Exact | Bare JSON | p50 ms | p95 ms | Req/s |
|:--|:--|--:|--:|--:|--:|--:|
| Qwen4 35B-A3B | Full | 93/96 | 96/96 | 85 | 150 | 10.50 |
| Qwen4 35B-A3B | Lookup | 92/96 | 96/96 | 98 | 163 | 9.69 |
| Glimmer 1.5 30B | Full | 96/96 | 96/96 | 605 | 1094 | 1.63 |
| Glimmer 1.5 30B | Lookup | 96/96 | 96/96 | 613 | 952 | 1.57 |
| Glimmer · prefix | Full | 94/96 | 96/96 | 215 | 258 | 4.93 |
| Glimmer · prefix | Lookup | 93/96 | 96/96 | 182 | 479 | 4.85 |
| Qwen3 14B AWQ | Full | 72/96 | 96/96 | 248 | 297 | 4.12 |
| Qwen3 14B AWQ | Lookup | 81/96 | 84/96 | 248 | 295 | 3.90 |

## Reading the plots

The [response time comparison](../assets/results.svg) uses a linear millisecond scale. The pass count includes the evidence check. The p95 includes incorrect answers too.

The [deadline curve](../assets/latency.svg) asks how many **correct** answers were available by each point in time. For each profile take the 96 lookup rows at concurrency three. Count every passing row with completion time at or below the threshold. A late or incorrect response contributes zero at that threshold. The time axis doubles at each tick. The height at each deadline gives the number of correct responses at or below it. On small screens the figure switches to the five thresholds below.

| Profile | 250 ms | 500 ms | 1 s | 2 s | 4 s |
|:--|--:|--:|--:|--:|--:|
| Qwen4 | 92 | 92 | 92 | 92 | 92 |
| Glimmer | 0 | 0 | 24 | 90 | 96 |
| Glimmer prefix | 12 | 51 | 93 | 93 | 93 |
| Qwen3 | 9 | 81 | 81 | 81 | 81 |

The [miss map](../assets/questions.svg) covers all 1,536 responses. Each question appears in two context modes at two concurrency levels with three repeats. A small square means 12 passes. A numbered cell counts failures out of 12. On narrow screens the map sums misses within each [group of eight questions](method.md#evidence-and-cases). Q16 accounts for every prefix failure, while uncertainty accounts for 48 of the 78 Qwen3 misses.

All values are descriptive. Deadlines were applied after the run. No requests were interrupted. [Grouped cases](../results/cases.csv) · [Artwork generator](../tools/render.py)

## Stage 1 · Does the assistant handle contradictions?

**Setup.** Start with Muse Glimmer 1.5 30B UD-IQ4_XS, a BF16 draft and low effort. Include all 64 records, a source requirement and explicit states for uncertainty. Record both useful answers and unsupported values.

**Observation.** All 192 full-context requests passed across the two concurrency levels. Q17 asks for the filter of Lyra-9. Both N33 and N61 are relevant and disagree. The model consistently cited both. This establishes a useful control for this small benchmark. It says little about unfamiliar phrasing beyond it.

**Decision.** Keep low effort as a quality baseline. [Trace](../results/glimmer.jsonl)

## Stage 2 · Does exact retrieval reduce end-to-end delay?

**Setup.** Keep the same weights and output contract. Extract exact IDs from the conversation. Preserve every attribute and contradictory row of the objects the user mentioned. Compare 32 questions in randomized order under both settings.

**Observation.** Standard Glimmer scored 192/192 with retrieval as well. At one request at a time, median latency changed from 605 to 613 ms. At three, p95 changed from 2,073 to 2,069 ms. Shorter evidence did not guarantee lower latency in this repeated workload.

**Decision.** Use lookup to constrain the records the model sees. Benchmark performance independently. Preserve full context as a control. Cache behavior was not isolated. [Retrieval source](../atlas.py) · [Per-case comparison](../results/cases.csv)

## Stage 3 · Can a response prefix cut latency?

**Setup.** Keep the Glimmer server running. Render the chat locally, check the template suffix, then start the answer inside the JSON state field. Count the two local calls in completion time. The token cap and endpoint change together.

**Observation.** On lookup with three clients p95 fell from 2,069 to 892 ms. Accuracy went from 96/96 to 93/96. Across all four conditions every failure was on Q16. The assistant used two valid records for the wrong object. A stricter JSON parser alone cannot fix this.

**Decision.** Treat this as a speed option when there is an independent way to resolve the requested subject. Keep a test for ordinals and references across turns. [Prefix trace](../results/glimmer-fast.jsonl)

## Stage 4 · Can a 14B model do the same job?

**Setup.** Switch to Qwen3 14B AWQ on vLLM with thinking disabled and a three-sequence limit.

**Observation.** With three clients, exact lookup raised the score from 72/96 to 81/96. In full context, Q17 returned the first filter value despite a conflicting second record. With lookup, the model failed our closed-set parser for 12 of the 96 responses. The empty evidence cases deserve separate attention.

**Decision.** Keep the smaller profile as a fast baseline. A general parser and the evidence-aware scorer should be tracked separately. [Qwen3 trace](../results/qwen3.jsonl)

## Stage 5 · How does Qwen4 compare on the same GPU?

**Setup.** Qwen4 35B-A3B UD-IQ4_XS, seppia, hybrid draft, host embeddings, INT8 KV, 32K context, batch cap three. All measurements use the same local dataset and scorer.

**Observation.** Full context gave 93/96 at 162 ms p95 with three concurrent requests. Q31 asks for Vale-5's period. An unsigned note about Vale-15 was present. The model cited N39 and N64 as a conflict even though N64 belongs to Foam-3. In lookup it sometimes asked for clarification on a fully specified but absent object.

**Decision.** Qwen4 is the latency leader here. Pair it with application checks that resolve the subject and distinguish a missing fact from an ambiguous question. It returned 370 exact answers out of 384 across the four conditions. [Qwen4 trace](../results/qwen4.jsonl)

## Stage 6 · Recheck the comparison

The [verifier](../tools/verify.py) reconstructs the available evidence, verifies one row per condition and repeat, recomputes labels and checks all 1,536 timings for structural consistency. It rebuilds the summary and CSV from the four result files. It cannot establish a second independent hardware run.

**Next experiment.** Pre-register a separate evaluation with held-out object aliases, alternate wording, nonmatching identifiers and newly authored conflicting facts. Compare retrieval recall and downstream accuracy under fixed context and decoding budgets. [New experiment template](run-template.md)

## Stage 7 · What changes with a Q8 draft?

With the same Glimmer prefix protocol and three clients, lookup p95 dropped from 892 to 466 ms at 93/96 correct. Full-context p95 rose from 617 to 752 ms. All 11 Q8 misses involved the same two-turn reference, Q16. Keep that failure visible when choosing a runtime. [Protocol, paired results and limitations](glimmer-q8.md)

## Stage 8 · Does the model know which object came first?

Reverse the object order, swap first for second and repeat in English and Russian. Holding the evidence fixed, replacing the ordinal with an exact code recovered 37 answers across 144 pairs, moving from 107/144 to 144/144. The grammar is intentionally narrow. [Paired results, controls and scope](ordinal-protocol.md)

## Stage 9 · What if the observations change between turns?

[Five versions of the same observations](refresh.md) distinguish an edited field from a missing one. Across 720 matched trials, Glimmer answered 519 correctly with a literal reference and 720 with an explicit code. With the requested field withdrawn, it scored 79/144 and 144/144 respectively. Every citation belonged to the supplied evidence even when the answer was wrong. Preserve the displayed order, refresh the evidence and verify the referenced subject.

## Stage 10 · Does the answer survive a change of wording?

[Regroup the observation revision trace](wording.md) by subject, field and evidence version. With a literal ordinal, 12 of 60 targets passed all four forms in all three rounds. With explicit object codes, 60 of 60 passed. The position comparison changed the list and the question together. This stage reuses the saved attempts offline.

## Citation checks and empty retrieval

28 December 2026 UTC. These studies follow one failure from the earlier log. An assistant can cite an ID it received and still answer the wrong question. The [research notes](safety.md#what-prompted-these-checks-in-december-2026) explain why source identity, permission checks and false refusals deserve separate controls.

### Stage 11 · What should be allowed through?

[Replay the archived observations](evidence.md) with three different display rules. Checking that each cited ID was visible let all 201 wrong literal replies through. Requiring at least one visible citation still let 173 through and blocked 79 correct missing states. Checking the resolved object, field and complete fact blocked all 201 errors and none of the 519 correct answers. These are existing responses. Blocking one does not answer the question.

### Stage 12 · Does a narrower context help?

[P1](premises.md) started with a plausible wrong clue. A reader mentioned a real value for a different object. With both objects in context, Glimmer answered 621/624 correctly. Limiting context to the requested field gave 480/624. It lost 141 matched comparisons and won none. Most extra errors occurred when the field was absent. [Examine the individual failures](premises.md#what-happened-when-the-observation-was-missing).

### Stage 13 · Can a completeness statement fix empty retrieval?

[P2](absence.md) used the remaining 36 selections from the same log. A constant sentence in the system prompt recovered 15 correct replies and lost two. Unsupported claims rose from 127 to 132. We rejected the change under the [predeclared rule](absence.md#decision-rule). Every unsupported value and citation matched one in the question. An ID in user text does not prove a record was supplied as evidence.

### Stage 14 · Can the application answer directly?

[P3](routing.md) repeated the P2 questions through two read policies. Both matched all 864 expected outcomes. Glimmer handled 432 confirmed single facts on the hybrid path. The direct path used no model. Prefer the latter for exact structured lookups. Keep validation and access checks on both paths. The controlled log has no external data latency.

### Stage 15 · Can an answer expire while it is being prepared?

[Replay a correct answer after a change of access or evidence](pending.md). In 396 controlled pairs, 72 pending reads survived and 324 were cancelled. A fresh request in those 324 cases returned the same fact 108 times, a different result 108 times and no access to a complete source 108 times. Each of the 36 original proposals is reused across 11 events. This offline replay adds no model measurements.

### Stage 16 · Which name selects the record?

[Compare three lookup policies](names.md) on 288 distinct questions and two note states, with additional permission and alias changes. Joining a note to the question produced 480 wrong selections. Separating them removed those errors. A parser for one quoted target and a lookup within the active grant recovered 384 previously refused answers. These are offline checks outside the model measurements.

### Counting the measurements

| Stage | Distinct input strings | Measured requests | With a model | Fully local lookup |
| --- | ---: | ---: | ---: | ---: |
| P1 · Retrieval scope | 96 | 1,872 | 1,872 | 0 |
| P2 · Completeness | 144 | 1,728 | 1,728 | 0 |
| P3 · Routing | Same 144 as P2 | 1,728 | 432 | 1,296 |
| Combined | 240 | 5,328 | 4,032 | 1,296 |

The 240 input strings include both languages and both wordings. The three experiments vary evidence versions, conditions and repetitions. Do not combine their scores into an overall accuracy estimate. Counts exclude warm-ups and the earlier replay. Each model request uses a template call and one generation.
