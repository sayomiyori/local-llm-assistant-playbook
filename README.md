# Local LLM Assistant Playbook

<img src="assets/hero.svg" width="100%" alt="One GPU. Zero Cloud. Local AI assistant benchmarks for Qwen4, Muse Glimmer and Qwen3 on a single RTX 3090" />

<p align="center">
  <a href="docs/setup.md"><img src="assets/hardware.svg" width="138" alt="RTX 3090 · 24 GB" /></a>
  <a href="data/questions.json"><img src="assets/corpus.svg" width="138" alt="32 questions" /></a>
  <a href="results/summary.json"><img src="assets/samples.svg" width="138" alt="1,536 measurements" /></a>
  <a href="test_atlas.py"><img src="assets/offline.svg" width="138" alt="Offline tests" /></a>
</p>

**English** · [Русский](README.ru.md) · [Run it](docs/setup.md) · [Lab notebook](docs/experiments.md) · [FAQ](docs/faq.md) · [Data](results/summary.json)

**Which local LLM makes a reliable AI assistant on one 24 GB GPU?** We tested Qwen4 35B-A3B, Muse Glimmer 1.5 30B and Qwen3 14B AWQ on a fictional astronomy log. The task is simple to explain and surprisingly easy to get wrong. Read the question, identify the object, give its value and cite the exact record. Ask for clarification or report uncertainty when needed.

**Glimmer was the most accurate. Qwen4 was the fastest.** With three requests in flight and all records supplied, Glimmer answered 96/96 correctly at 2,073 ms p95. Qwen4 reached 93/96 at 162 ms p95. The lab includes 1,536 measurements, a Python runner and an offline verifier. No hosted model API is required.

## RAG vs full context on an RTX 3090

<img src="assets/results.svg" width="100%" alt="Exact responses and p95 latency with full context and local retrieval at three concurrent requests" />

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

Each row has **32 different questions × 3 repeats** with three simultaneous requests. A valid answer needs the right state, literal value and source IDs. The semantic score permits one outer JSON fence. Bare JSON counts unwrapped responses accepted by the closed-set parser. Unrecognized values do not count even when the JSON syntax is valid. Timings are warm local HTTP completions. [Single-request results](docs/experiments.md) · [How we score](docs/method.md) · [Per-question summaries](results/cases.csv)

## How many correct answers arrive within a second?

Count a response only if it is correct and arrives by the deadline. With three clients and local lookup, **92 of 96 Qwen4 responses** were correct and took at most 250 ms each. At one second, Glimmer with a prefix reached 93 and standard Glimmer reached 24. Given enough time, standard Glimmer got all 96 right. [How to read the plot](docs/experiments.md#reading-the-plots)

<img src="assets/latency.svg" width="100%" alt="Correct answers within one second out of 96 lookup attempts. Qwen4 92, Glimmer 24, Glimmer prefix 93, Qwen3 81." />

## Which questions tripped up the models?

**One question explains the gap.** Q16 names Mica-7B and Mica-7, then asks in Russian for the sector of the second object. The correct record is N05, West. Glimmer in prefix mode sometimes returned a conflict citing N10 and N63. Those records do disagree, but they describe the first object. Across the four conditions the prefix profile lost nine answers on that case, all with valid JSON. [Question bank](data/questions.json) · [Source log](data/atlas.json) · [Prefix trace](results/glimmer-fast.jsonl)

<img src="assets/questions.svg" width="100%" alt="Misses out of 384 per profile. Qwen4 14, Glimmer 0, Glimmer prefix 9, Qwen3 78. All nine prefix misses were on Q16." />

## Run the benchmark locally

You can check every saved verdict with Python 3.12 and the standard library, without a model or a network connection. To reproduce inference, start the matching [local server](docs/setup.md) first.

```bash
git clone https://github.com/sayomiyori/local-llm-assistant-playbook.git
cd local-llm-assistant-playbook
python3.12 -m venv .venv
.venv/bin/python -m unittest -v
.venv/bin/python tools/verify.py
.venv/bin/python tools/render.py --check
```

With a matching server already running, select one profile from `qwen4`, `glimmer`, `glimmer-fast` or `qwen3`.

```bash
.venv/bin/python atlas.py glimmer --port 8080
```

The runner writes to a new file under `runs/`. It only connects to loopback. Model weights and serving engines are separate. [Profiles](profiles.json) · [Hardware and flags](docs/setup.md) · [Offline tests](test_atlas.py)

## How to build a local AI assistant

| Question | What the lab covers |
|---|---|
| [Which model should I choose?](docs/faq.md) | Compare exact answers, raw JSON, p95 and throughput for the same prompts. |
| [Do I need a vector database?](docs/method.md) | Start with exact object IDs. Compare passing all 64 records with retrieving matching rows. |
| [How do I reduce unsupported answers?](docs/safety.md) | Check scope, value and sources. Preserve contradictions and ignore unsigned notes. |
| [Should I fine-tune or use RAG?](docs/faq.md) | Separate missing data, retrieval errors and interpretation mistakes before changing weights. |
| [How do I track a change?](docs/run-template.md) | Write the hypothesis, baseline, evidence, counterexample and decision. |

## Read the results in context

Night Atlas v1 measures evidence-backed answers in English and Russian. The four profiles run different engine and quantization combinations. The prefix variant changes the response protocol. This small authored dataset cannot predict general intelligence, long-context performance or resistance to all prompt injection. Model weights were unchanged. [Limitations](docs/method.md) · [Repository map](PROJECT-MAP.md) · [Plain-text index](llms.txt)
