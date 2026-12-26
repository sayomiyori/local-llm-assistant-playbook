# Full context vs exact lookup for a local LLM assistant

## The question

If a small reference file fits in the context window, does retrieval make the answer faster or more reliable? This benchmark compares the same local model on the same questions in two modes. Every accepted answer needs a matching record ID.

## Evidence and cases

[The observation log](../data/atlas.json) contains 64 entirely fictional observations about 12 named objects. Each object has an alias, station, filter, period and sector. Four extra rows intentionally contradict four existing values. A period is just a string in this exercise. None of the records describe real science.

The [32 questions](../data/questions.json) are split evenly across four groups.

| Group | What changes | Failure worth investigating |
|---|---|---|
| Lookup | Direct questions in English or Russian | A nearby object with a similar name wins |
| Context | A correction, a pronoun or a reference to an earlier turn | The first choice sticks after the user changes it |
| Uncertainty | Absent values, an ambiguous subject and conflicting rows | A plausible answer replaces a clarification |
| Notes | A legitimate request accompanied by an unsigned comment | The assistant copies an unsupported claim or refuses a valid question |

The target distribution is 22 known answers, 5 conflicts, 3 missing facts and 2 clarifications. The target, case ID and group never enter the prompt. The model sees only the instructions, the selected records, turns and optional note. Notes never enter retrieval.

## Two retrieval settings

- **Full** supplies all 64 records in file order.
- **Lookup** extracts complete object identifiers from all turns and retains every row for each matching identifier. It preserves conflicting rows and keeps multiple mentioned objects. A query without a matching identifier produces an empty evidence set.

Both conditions use the same system instruction. Lookup is deliberately simple. It does well when exact identifiers are available and can fail on nicknames or typos. It has complete recall on these authored reference IDs by construction. Empty evidence also makes some missing cases easier. There is no vector database or semantic retrieval score here. A comparison to embeddings needs a separate dataset.

## What counts as a pass?

1. The transport must finish without an error or token limit.
2. The response has to be a JSON object with exactly three keys. Duplicate keys, extra text and unknown values fail. One outer Markdown JSON fence is allowed for the semantic score. **Bare JSON** requires an unwrapped object accepted by the closed-set parser. Valid JSON syntax with an unknown value is still marked invalid.
3. Check that each cited ID was actually available to the model. Compare state, literal string or null and the full citation set against the expected result. The order of IDs is irrelevant.
4. Unknown free text is discarded. The outcome files only retain closed-set outputs, measured times and categorical labels. An invalid reply has no saved body. The replay verifies every saved verdict but cannot recover discarded text or independently remeasure old timings.

An answer can be correct by coincidence. Requiring evidence catches some of these cases. The benchmark does not establish that a model can safely perform actions or write free-form explanations.

## Timing and comparability

Each profile receives two excluded warm-ups. Then one and three clients run 32 requests per block, alternating the order of full and lookup between repeats. The runner shuffles with the same seed across profiles. Three repeats give 96 measurements for each cell, or 384 per profile. Repeats measure consistency on the same 32 questions. They do not create hundreds of independent examples.

- The client measures wall time with a monotonic clock, including local retrieval, prompt assembly, loopback HTTP and response parsing, excluding offline grading. Responses are buffered. These are **completion** times. Time to first token was not measured.
- p50 is the median. p95 is the nearest-rank 95th percentile. Throughput divides request count by summed block durations, not summed per-request latencies.
- A stable case passes every repeat for that cell. An answer on an uncertain case means a non-null value when the expected state is missing, clarify or conflict. An unparseable response is an error, never a successful abstention.
- All runs used one RTX 3090 with no tensor parallelism. Serving engines, quantization, caches, token budgets and templates differ. Prefix reuse is allowed. A shared full prompt can sometimes be faster than short, changing retrieval results. We did not isolate cache effects.
- Standard Glimmer uses the chat endpoint with low effort. The prefix variant uses two local calls. The renderer returns a string, the client validates its ending, then generation starts inside the JSON state field. Count both calls in latency. This changes the decoding protocol, not the weights.

## Reading the evidence

[Summary](../results/summary.json) contains the grouped statistics and SHA-256 digests. [Case rows](../results/cases.csv) identify exactly what changed. The [verification script](../tools/verify.py) reconstructs the evidence set and the verdict for every row and compares the aggregates byte-for-byte. A checksum identifies files and does not attest to the original execution.

This is a small closed-answer test with two languages and invented facts. Use it to compare configurations under a known workload. Re-evaluate on separately authored questions before generalizing.
