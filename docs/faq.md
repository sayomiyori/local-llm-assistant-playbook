# Building a local LLM assistant on a single GPU

## Which model should I run on a 24 GB GPU?

For this source-selection task, start with standard Glimmer when exactness is the priority. It passed all 384 requests. Start with Qwen4 if completion latency matters more and the application can check each answer independently. It passed 370/384, and its p95 with all records and three concurrent requests was 162 ms. The Glimmer prefix variant sits between these profiles on full-context latency and passed 375/384. Qwen3 passed 306/384.

The answer depends on the task, quantization and engine. This is a fixed-output reading test on a fictional log. It does not evaluate creative writing, general knowledge, function execution or long multi-agent tasks. See the [run-by-run evidence](../results/summary.json).

## Do I need RAG if my notes already fit?

Test both. For a small body of stable reference material, a repeated full prefix may be inexpensive. Lookup helps limit what the model sees and makes the evidence easier to inspect. In our direct comparison with three concurrent requests, standard Glimmer scored 96/96 for both. Its p95 was 2,073 ms for all records and 2,069 ms for exact lookup. That difference is too small to treat as a clear win.

Our lookup first extracts object IDs, then supplies all matching records. It does not use embeddings. If a conversation contains several names, keeping them all can make a reference to “the second one” hard to resolve. If identifiers are absent, retrieval needs another strategy. Use alias handling, lexical ranking or semantic retrieval and measure recall before grading the model.

## Why did a smaller context sometimes take longer?

A shorter prompt changes the amount of work and the prefix available to reuse. The request queue, generated length, reasoning behavior and server implementation also affect the total. These experiments allow cache reuse and do not attribute any difference to one cause. To isolate caching, rerun with matched engine settings, record cache hits and alternate repeated and new prefixes.

## How can I reduce hallucinations?

Keep validated facts outside the model. Ask it to select a value with the record IDs it used. On the application side, check whether those records match the requested object, attribute, value, revision and permissions. If two active sources disagree, preserve the disagreement. If the object is missing, ask for a name. If the object is identified and the field is absent, mark it unknown. See the [grounding checklist](safety.md).

## How can I inspect one failure without downloading a model?

Run the [case viewer](../tools/inspect_case.py) from the root of this repository. It validates the saved rows and prints each repetition, the citation and the display decision.

```sh
.venv/bin/python -B tools/inspect_case.py N34.en.hint.withdrawn
.venv/bin/python -B tools/inspect_case.py P14.ru.hint.withdrawn
```

The first question asks for the period of Lyra-9. A note mentions 29 from N04. All six model proposals across the two [P2 prompt versions](absence.md) repeated that value and ID even though the application supplied no matching observations. N04 is about Mica-7. The [P3 read policies](routing.md) both returned a verified missing state without asking the model for this case.

The second example has a real, visible source for the wrong subject. Compare the three [P1 contexts](premises.md). The offline decision `other_object` catches a different problem from `not_supplied`.

Use any key from the `q` field of a [P1](../results/premises/trace.jsonl) or [P2](../results/absence/trace.jsonl) row. P3 uses the same keys as P2.

## Can I treat zero search hits as a missing fact?

Only a complete lookup for an identified, authorized selection can establish absence within that source. An incomplete index, an unavailable source and a denied request need a different outcome. [The in-memory example](../scopes.py) invalidates pending answers on a failed refresh or revoked grant. Its direct path requires an exact object and field. Free-form questions can still require clarification.

## Is valid JSON enough?

No. In the prefix experiment, all 384 replies were bare JSON. Nine selected the wrong state on Q16. The two cited IDs actually existed. Both described a different object from the one requested. A parser can catch malformed JSON. A domain check has to catch a valid reference to the wrong entity. [Q16 and its target](../data/questions.json) · [Measured trace](../results/glimmer-fast.jsonl)

## When should I fine-tune instead of adding retrieval?

Separate knowledge mistakes from interpretation mistakes. If the requested record is missing or stale, fix the data source. If an identifier is consistently missed, improve normalization or retrieval. For systematic intent or formatting mistakes after those changes, test a small adapter against a frozen baseline on unseen questions. Keep contradictory examples and measure overconfident answers. No adapter was trained in this experiment.

## Can I use another inference server?

Yes, with a matching client adapter. The ordinary profiles use a local chat-completions endpoint. Model aliases and reasoning switches are engine-specific. The Glimmer prefix variant additionally expects a compatible renderer and completion endpoint. Add a profile with new results and document the changes. Never reuse the name of a measured run for a different configuration.

## What should I measure besides tokens per second?

Track exact answers, citation errors, unsupported answers, clean abstentions, consistency, p50, p95 and throughput. Keep queue time and time to first useful output separate from completion latency when implementing a streaming interface. The current benchmark times complete buffered responses. Report context length and concurrency alongside every number. See the [method](method.md) and [experiment template](run-template.md).
