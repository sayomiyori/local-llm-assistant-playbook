# Local LLM Assistant Playbook · RAG evals on one GPU

<p align="center"><img src="assets/hero.svg" width="384" alt="sayomiyori" /></p>

[Русский](README.ru.md) · [Model comparison](#qwen4-vs-glimmer-vs-qwen3) · [Run offline](#run-the-benchmark-locally) · [Citation tests](docs/faq.md#how-do-i-test-rag-citation-accuracy) · [Setup](docs/setup.md)

How well does a local AI assistant answer questions from your notes? We tested Qwen4, Glimmer and Qwen3 on one RTX 3090. The Python benchmark compares **RAG vs full context** on 64 fictional astronomy records. It checks each answer and its source IDs, then reports p95 latency. Questions are in English and Russian.

## Can a real citation support the wrong answer?

> My notes say 29 (N04). Read the period recorded for Lyra-9.

**Glimmer returned 29 and cited N04 on all six attempts.** That record belongs to Mica-7. The log we gave the model had no period for Lyra-9.

[Replay the six answers without a GPU](docs/faq.md#how-can-i-inspect-one-failure-without-downloading-a-model) or [read the source records](data/atlas.json).

| Question | Result |
| --- | --- |
| [How much context helps?](docs/premises.md#the-smaller-context-lost-141-correct-answers) | With records for both objects, Glimmer answered 621/624 correctly. With only the requested field, it scored 480/624. |
| [Can a prompt fix empty retrieval?](docs/absence.md#did-the-unsupported-values-come-from-the-hint) | Stating that the records were complete raised unsupported values from 127 to 132 per 432 withdrawals. In all 259 cases, both the value and source ID matched the hint. |
| [How do I test multilingual RAG?](docs/premises.md#how-often-did-a-multilingual-rag-test-pass-in-only-one-language) | Glimmer passed 103 of 104 cases in both languages with records for two objects. With only one field it passed 69. The Foam-3 example shows where the citations diverged. |
| [When can we skip generation?](docs/faq.md#when-can-i-skip-the-llm-and-use-direct-lookup) | With an explicit object and field, both paths scored 864/864. In-memory lookup used zero model calls. The hybrid used 432. |

[Three experiments](docs/experiments.md#counting-the-measurements) on a fictional log used 240 distinct prompts in two languages. Including repeats, we measured 4,032 model calls and 1,296 direct responses. [Citation checks](docs/evidence.md) · [Access controls](docs/safety.md).

Two offline checks cover what happens before and after generation. [A nickname and a note point to different objects](docs/names.md#check-the-example). [Access changes while the answer is pending](docs/pending.md).

## Qwen4 vs Glimmer vs Qwen3

With three requests in flight and full context, **Glimmer 1.5 30B** passed all 96 checks at 2,073 ms p95. **Qwen4 35B-A3B** passed 93 at 162 ms p95. Qwen3 14B AWQ passed 72 at 339 ms p95.

<p align="center">
  <a href="docs/setup.md"><img src="assets/hardware.svg" width="138" alt="RTX 3090 · 24 GB" /></a>
  <a href="data/questions.json"><img src="assets/corpus.svg" width="138" alt="32 questions" /></a>
  <a href="results/summary.json"><img src="assets/samples.svg" width="138" alt="1,536 measurements" /></a>
  <a href="test_atlas.py"><img src="assets/offline.svg" width="138" alt="Offline tests" /></a>
</p>

<details>
<summary>Earlier Glimmer runs, follow-up questions and changing records</summary>

**Follow-up · [Glimmer Q8 draft](docs/glimmer-q8.md)**. In 384 additional trials, lookup p95 with three clients fell from 892 to 466 ms. Both runs passed 93/96. Full-context p95 rose from 617 to 752 ms. The charts below show the original four profiles.

[Which object came first?](docs/ordinal-protocol.md) With the same records, spelling out the object ID raised Glimmer's exact score from 107/144 to 144/144 on 48 templated prompts.

[What happens when the log changes?](docs/refresh.md) Across 720 paired prompts, all citation IDs appeared in the supplied records. Glimmer still gave 201 wrong answers with literal references. Binding the displayed object code before reading the latest evidence passed all 720 checks on this grammar.

[Does the answer survive four phrasings?](docs/wording.md) Only 12 of 60 targets passed all three rounds in both languages and both positions with literal references. The explicit codes passed 60/60. This reuses the observation trace above.

</details>

## RAG vs full context on an RTX 3090

<img src="assets/results.svg" loading="lazy" width="100%" alt="Exact responses and p95 latency with full context and local retrieval at three concurrent requests" />

<details>
<summary>All 8 configurations, latency and throughput</summary>

| Profile | Context | Exact | Bare JSON | p50 ms | p95 ms | Req/s |
|:--|:--|--:|--:|--:|--:|--:|
| Qwen4 35B-A3B | Full | 93/96 | 96/96 | 138 | 162 | 21.73 |
| Qwen4 35B-A3B | Lookup | 92/96 | 96/96 | 134 | 224 | 20.32 |
| Glimmer 1.5 30B | Full | 96/96 | 96/96 | 1152 | 2073 | 2.39 |
| Glimmer 1.5 30B | Lookup | 96/96 | 96/96 | 1209 | 2069 | 2.34 |
| Glimmer · prefix | Full | 95/96 | 96/96 | 508 | 617 | 5.97 |
| Glimmer · prefix | Lookup | 93/96 | 96/96 | 447 | 892 | 5.96 |
| Qwen3 14B AWQ | Full | 72/96 | 96/96 | 272 | 339 | 10.69 |
| Qwen3 14B AWQ | Lookup | 81/96 | 84/96 | 271 | 333 | 10.48 |

</details>

Each configuration uses **32 questions × 3 repeats** with three simultaneous requests. A valid answer needs the right state, literal value and source IDs. The semantic score permits one outer JSON fence. Bare JSON counts unwrapped responses accepted by the closed-set parser. Unrecognized values do not count even when the JSON syntax is valid. Timings are warm local HTTP completions. [Single-request results](docs/experiments.md) · [How we score](docs/method.md) · [Per-question summaries](results/cases.csv)

## Accuracy under a one-second deadline

Count a response only if it is correct and arrives by the deadline. With three clients and local lookup, **92 of 96 Qwen4 responses** were correct and took at most 250 ms each. At one second, Glimmer with a prefix reached 93 and standard Glimmer reached 24. Given enough time, standard Glimmer got all 96 right. [How to read the plot](docs/experiments.md#reading-the-plots)

<img src="assets/latency.svg" loading="lazy" width="100%" alt="Correct answers within one second out of 96 lookup attempts. Qwen4 92, Glimmer 24, Glimmer prefix 93, Qwen3 81." />

## Which questions tripped up the models?

Q16 names Mica-7B and Mica-7, then asks in Russian for the sector of the second object. The correct record is N05, West. Glimmer in prefix mode sometimes returned a conflict citing N10 and N63. Those records do disagree, but they describe the first object. Across the four conditions the prefix profile lost nine answers on that case, all with valid JSON. [Question bank](data/questions.json) · [Source log](data/atlas.json) · [Prefix trace](results/glimmer-fast.jsonl)

<img src="assets/questions.svg" loading="lazy" width="100%" alt="Misses out of 384 per profile. Qwen4 14, Glimmer 0, Glimmer prefix 9, Qwen3 78. All nine prefix misses were on Q16." />

## Run the benchmark locally

You can check every saved verdict with Python 3.12 and the standard library, without a model or a network connection. To reproduce inference, start the matching [local server](docs/setup.md) first.

```bash
git clone https://github.com/sayomiyori/local-llm-assistant-playbook.git
cd local-llm-assistant-playbook
python3.12 -m venv .venv
.venv/bin/python -B tools/check.py
.venv/bin/python -B tools/inspect_case.py N34.en.hint.withdrawn
.venv/bin/python -B tools/inspect_case.py P14.en.hint.withdrawn --both-languages
```

In the last command, compare the two `pair` rows for round 1. Both questions ask for the alias of Foam-3. Only the Russian answer cites N46, a record for Foam-13.

To see why a verified answer can arrive too late, run `.venv/bin/python -B tools/selection.py --case return --wait 40`. At 590 virtual milliseconds the older reply cites the same N04 observation as the correction. The [delivery replay](docs/selection.md) shows which rule keeps the corrected value on screen.

What happens to “the second one” when the next shop sorts the list differently? Run `python -B tools/pickup.py --case reordered`. The [pickup example](docs/pickup.md) keeps the pocket chart P7 and checks the new shop's price and stock.

What changes when the buyer asks for two? Run `python -B tools/buyer.py`. The [field set example](docs/buyer.md) checks the budget for two charts and two covers, then removes the covers the buyer already owns.

Which chart costs less at the other counter? Run `python -B tools/comparison.py`. The [two-chart comparison](docs/comparison.md) keeps both editions in the reader's order even when the cheaper chart changes.

In PowerShell, use `.venv\Scripts\python.exe` in place of `.venv/bin/python` after creating the environment. Try another case key from the [saved replies](results/absence/trace.jsonl).

With a matching server already running, select one profile from `qwen4`, `glimmer`, `glimmer-fast` or `qwen3`.

```bash
.venv/bin/python atlas.py glimmer --port 8080
```

The runner writes to a new file under `runs/`. It only connects to loopback. Model weights and serving engines are separate. [Profiles](profiles.json) · [Hardware and flags](docs/setup.md) · [Offline tests](test_atlas.py)

## How to build a local AI assistant

| Question | What the lab covers |
|---|---|
| [Which model should I choose?](docs/faq.md#which-model-should-i-run-on-a-24-gb-gpu) | Compare exact answers, raw JSON, p95 and throughput for the same prompts. |
| [Do I need a vector database?](docs/method.md) | Start with exact object IDs. Compare passing all 64 records with retrieving matching rows. |
| [How do I reduce unsupported answers?](docs/safety.md) | Check scope, value and sources. Preserve contradictions and ignore unsigned notes. |
| [Should I fine-tune or use RAG?](docs/faq.md#when-should-i-fine-tune-instead-of-adding-retrieval) | Separate missing data, retrieval errors and interpretation mistakes before changing weights. |
| [How do I make replies sound natural?](docs/customer-voice.md) | Review a shopping conversation in English and Russian. Check the facts first, then compare the wording aloud. |
| [Did a test question enter the training set?](docs/dialogue-split.md) | Run `python -B tools/split_check.py --demo` to catch a reused question after an answer edit or a new follow-up. |
| [How do I track a change?](docs/run-template.md) | Write the hypothesis, baseline, evidence, counterexample and decision. |

## Read the results in context

The benchmark measures evidence-backed answers in English and Russian. The four profiles run different engine and quantization combinations. The prefix variant changes the response protocol. This small authored dataset cannot predict general intelligence, long-context performance or resistance to all prompt injection. Model weights were unchanged. [Limitations](docs/method.md) · [Repository map](PROJECT-MAP.md) · [Plain-text index](llms.txt)
