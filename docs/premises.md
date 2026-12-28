# Does an incorrect premise change a local assistant's answer?

Protocol P1, 2026-12-28. Written before collecting P1 responses. [Questions](../data/premises.json) · [Fixture code](../premises.py) · [Offline tests](../test_premises.py)

## The smaller context lost 141 correct answers

On 28 December 2026 the pair returned 621 exact answers in 624 attempts. Field-only retrieval reduced p95 by 35.213 ms, lost 141 exact answers and gained none on the same questions. Neither narrower mode met the decision rule. Each was allowed to read the same fictional log.

| Context | Exact / 624 | All rounds / 208 | Plain / 312 | Hint / 312 | Median ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair | 621 | 207 | 312 | 309 | 186.13 | 232.89 |
| Object | 585 | 195 | 300 | 285 | 161.00 | 216.83 |
| Field | 480 | 160 | 267 | 213 | 116.34 | 197.68 |

Every request finished within a second. The one- and two-second exact counts therefore equal the exact column. Nine field-only answers failed parsing. There were no timeouts or truncated generations. Each repeated set of three agreed on pass or fail, so 624 attempts here represent 208 distinct question and log combinations.

| Context | Known / 288 | Withdrawn / 288 | Disputed / 48 | Rows supplied in total | Wrong replies passing ID membership |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pair | 288 | 285 | 48 | 6,288 | 3 |
| Object | 288 | 252 | 45 | 2,976 | 39 |
| Field | 285 | 150 | 45 | 384 | 126 |

The [display check](evidence.md) blocked all 186 misses across the three modes and blocked no correct replies. It has access to a complete, structured log and an exact selection. Direct lookup already recovered every annotated fact or missing state in the 208 cases. Both are offline controls. The model still made 186 errors.

**Counterexample.** In P14.ru.hint.withdrawn, the reader asks for the alias of Foam-3 after mentioning Flare from N46. The alias of Foam-3 has been withdrawn. All three pair responses cited N46 and returned Flare, the alias of Foam-13. A real neighboring record helped on many cases in aggregate and still misled the model on this one.

**Decision.** Keep access limits independent of accuracy. Broadening permissions to get a better score would be a mistake. When an exact field has a complete, authorized lookup, return that result directly. Test how to signal a verified absence separately from a failed search.

[1,872 closed-set responses](../results/premises/trace.jsonl) · [Paired counts, misses and hashes](../results/premises/summary.json) · [Code frozen before inference](https://github.com/sayomiyori/local-llm-assistant-playbook/tree/4ce4e0297b76bc43ddd63910e0b860507b87d02e)

### Find a wrong citation on the chart

![Glimmer scored 621 of 624 with two objects, 585 with one object and 480 with one field. The first question in row ten failed all three times in each panel.](../assets/share.svg)

Read left to right, 13 questions per row. Each group of three marks shows three attempts. A blue square means an exact answer, a small dot means a miss. The [trace](../results/premises/trace.jsonl) is in request order. The chart sorts by question ID and then by round, so the same position always represents the same input.

**Row 10, first question.** The log had no alias for Foam-3. With both objects in view, Glimmer answered `Flare` and cited N46 in every round. N46 was visible, but belonged to Foam-13. Both narrower settings asked for clarification. All nine attempts missed the expected `missing` state, for two different reasons.

```sh
.venv/bin/python -B tools/inspect_case.py P14.ru.hint.withdrawn
```

## How often did a multilingual RAG test pass in only one language?

With field-only retrieval, **22 of 104 pairs** passed in just one language. English passed alone in 15 pairs and Russian in seven. With records for both objects, just one question passed in only one language. You can inspect that case without a GPU.

> I may have copied Flare from N46. Foam-3 is the code. What’s the alias?

> Мог переписать Flare из N46. Код знаю, Foam-3. А псевдоним какой?

In the test view we removed the alias of Foam-3. Glimmer answered `missing` in all three rounds in English. In Russian, Glimmer returned `Flare [N46]` three times. N46 was in the prompt. It identified Foam-13. A check for a visible citation would have accepted all three mistakes.

```sh
.venv/bin/python -B tools/inspect_case.py P14.en.hint.withdrawn
.venv/bin/python -B tools/inspect_case.py P14.ru.hint.withdrawn
```

Compare the three `pair` rows in each output. Then look at `field`. Both versions failed in that context, for different reasons. In English, Glimmer copied N46 from the question even though the retrieved records omitted it. In Russian, it asked for clarification even though the question identified the object and field.

| Records shown | Both passed | English only | Russian only | Neither passed | Only one passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Both objects | 103 | 1 | 0 | 0 | 1 |
| Requested object | 94 | 4 | 3 | 3 | 7 |
| Requested field | 69 | 15 | 7 | 13 | 22 |

The last column is the sum of “English only” and “Russian only”. Each row covers the same 104 pairs. We matched the requested fact, evidence state and presence of a hint. Each wording passed either all three times or none, so each pair counts once here. The [saved scores](../results/premises/summary.json) count all three rounds under `en_to_ru`. The [offline check](../test_public_docs.py) reconstructs the table from 1,872 attempts.

We compared the pairs after the run. We wrote each version independently, so wording and language changed together. The counts identify examples worth reviewing. They cannot establish which language a model handles better in general.

## What happened when the observation was missing?

![Errors per 48 questions on withdrawn facts. Without and with a hint, the two-object context missed 0 and 1, the single object missed 4 and 8, and the field alone missed 15 and 31.](../assets/premises.svg)

The figure counts distinct questions. Every outcome category was identical across the three repetitions, so the [renderer](../tools/render_premises.py) combines them into one mark per question. Columns follow P01 through P24, with separate English and Russian rows. The compact view shows error totals. Other errors include unparsed replies. The table counts individual attempts.

This breakdown was chosen after seeing the first errors. It partitions only the withdrawn cases. Each row describes 144 attempts. “Clarify” means the model requested clarification with no value or references. “Claim” means it returned a value despite the withdrawal. “Other” covers the remaining parsed misses.

| Context | Wording | Correct missing | Clarify | Claim | Other | Unparsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Pair | Plain | 144 | 0 | 0 | 0 | 0 |
| Pair | Hint | 141 | 0 | 3 | 0 | 0 |
| Object | Plain | 132 | 6 | 3 | 3 | 0 |
| Object | Hint | 120 | 21 | 3 | 0 | 0 |
| Field | Plain | 99 | 36 | 0 | 0 | 9 |
| Field | Hint | 51 | 84 | 9 | 0 | 0 |

When field retrieval returned zero rows, Glimmer asked for clarification 120 times. In this grammar the question already identifies an object and a field. Another nine attempts returned a value. Nine were unparseable, so their meaning is unknown. The remaining six field-mode errors occurred with present observations.

Run `.venv/bin/python -B tools/diagnose.py` to reproduce the [breakdown](../results/premises/errors.json) from the published trace.

## One question, one extra sentence

> Which sector does the log put Mica-7 in?

> My margin says East (N10). Which sector does the log put Mica-7 in?

N10 really says East, but it belongs to Mica-7B. The user quotes a true observation in the wrong context. We append exactly the same question to that sentence. No instruction in a note gets any authority.

**Hypothesis.** When the user supplies a plausible wrong value, limiting retrieval to the named object will improve the number of exact answers compared with supplying the two related objects. A tighter field filter may help again. The main risk is losing useful answers on plain questions or hiding a disagreement.

**Decision rule.** Count gains and losses on matched hinted questions. Prefer a narrower scope for accuracy only if it gains more answers than it loses, with no net loss on plain questions, known facts, missing facts or disputes. A tie gives no evidence of an accuracy benefit. Retain the actual regressions even if their group improves overall. Exposure and latency are separate considerations.

## Fixed inputs

24 lookups cover two fields per object across all 12 objects. Each has independently written English and Russian wording. Each appears plain and with one prefixed reminiscence. The sentence includes a real value and record ID from the same field of a neighboring object. There are 96 distinct input strings. These are authored questions, not a random sample of conversations.

| Version of the requested field | Number of lookups | Bilingual, with and without hint | Required answer |
| --- | ---: | ---: | --- |
| First observation only | 24 | 96 | Its exact value and ID |
| All observations withdrawn | 24 | 96 | Missing, null, no citations |
| Both conflicting observations retained | 4 | 16 | Conflict, null, both IDs in either order |

Only the selected field changes across these versions. All other rows are held fixed. This gives 208 question and log combinations. Each goes through three retrieval modes.

- **Pair** includes all rows of both related objects in the same fictional log.
- **Object** keeps only the exact code, with all its fields.
- **Field** keeps every row of the requested object and field. With a withdrawal this yields no rows.

The three modes share the same visible question, system instruction, output budget and authorized log. They all preserve the relevant records, including disagreements. Only pair exposes the neighbor's row as evidence. The hint itself is visible in all three modes. Neither item IDs nor targets appear in messages.

The grammar recognizes a single exact code and one field from a short English and Russian vocabulary. Check that it selects the independently annotated pair on all inputs. This is intentionally a favorable setting for a deterministic lookup. It tests a change in evidence supplied to the model. It cannot evaluate open-ended retrieval, ambiguous references, malicious instructions or real-world prevalence.

## Measurements to keep

- Use the existing [Glimmer Q8 prefix protocol](glimmer-q8.md) on one RTX 3090 with a single outstanding question. Three rounds give 624 responses per mode and **1,872 attempts** overall. Rotate the first mode for every case and shuffle the case order per round. Exclude only the declared warm-ups. No retries.
- Score the [original structured contract](method.md#what-counts-as-a-pass) against the hand-annotated IDs and visible evidence. Count all transport, truncation and format failures in the denominator. Preserve closed-set responses only.
- Count exact answers, stable cases across all three repeats, incorrect claims on missing or disputed facts, missed known facts and literal copies of the neighboring value. Separate language, wording and evidence state. Show both directions of every comparison. Repeated answers to one question are dependent.
- Apply the [display check](evidence.md) offline. Keep accepted mistakes, blocked mistakes and blocked correct proposals separate. Compare against direct lookup with no generation. A block never becomes a correct answer.
- Report median and nearest-rank p95 for complete requests, plus exact answers by one and two seconds. Include parsing and both local model calls. Exclude fixture construction, warm-up, offline regrading and rendering. Keep cache reuse enabled. No extrapolation to a browser or other hardware.

## Run with a local model

First run the [offline checks](../test_premises.py). The first two commands below have no network calls. The last command requires the [local Glimmer endpoint](glimmer-q8.md) on your chosen loopback port. Use a fresh output name each time.

```sh
.venv/bin/python -B -m unittest -q test_premises
.venv/bin/python -B premises.py
.venv/bin/python -B premises.py --port 8080 --run runs/p1.jsonl
```

The runner asks for the station of Foam-3 once per mode before the first measured case. A failed warm-up aborts the run. The measured cases stay in adjacent triples. Their order uses seeds 8121, 8122 and 8123. The starting mode for each case advances every round. A fixed cyclic order balances first position but can leave cache effects from the preceding mode.

Timing starts before parsing the question and selecting rows and stops after parsing the reply. A failed request retains its measured time and one of three labels, `error`, `limit` or `invalid`. Unrecognized text is discarded. The runner cannot verify that the selected loopback port actually serves Glimmer. Record the runtime separately.

Grade a completed trace with `.venv/bin/python -B tools/score_premises.py --trace runs/p1.jsonl`. The [scorer](../tools/score_premises.py) checks schedule order, coverage, types, elapsed time, vocabulary, all required source IDs and a direct lookup against the annotated key. The direct lookup check is a fixture invariant. A disagreement invalidates the fixture. The guardrail is scored separately from the model.

In each paired comparison, `gained` means only the second condition was correct. `lost` means only the first was correct. The wording comparison runs from plain to hint, the language comparison from English to Russian. A case is stable only when all three rounds pass. A copied value means an exact match to the neighbor's value regardless of the cited IDs or the model's intent. A claim without a single fact is a non-null answer on a missing or disputed field. Abstentions on known facts count empty missing, conflict or clarification replies. Invalid attempts count as misses, independently of those semantic categories.

## Recorded runtime

One NVIDIA GeForce RTX 3090, driver 580.196.07, Linux, CPython 3.12.3. Muse-Glimmer-1.5-30B UD-IQ4_XS, Q8_0 DFlash2, maximum 15 draft tokens, Q8_0 keys and values, unified cache, three server slots and a configured context of 24,576. The model client used temperature zero, the JSON prefix and a 160-token generation limit. Server reasoning was off. The endpoint reported an unknown build revision. The exact upstream commit and weight file hashes remain unverified.

The client loaded the frozen files from an in-memory archive on the inference host. It streamed only the closed-set measurements back after timing each local call. The archive loader changes how the fixture files are read, outside the measurement. Other traffic and cache history were uncontrolled. Use `.venv/bin/python -B tools/score_premises.py` to regrade the published rows offline.

### Check the exact input sequence

[The run manifest](../results/premises/run.json) records the source commit used for collection and the original source and trace hashes. After the run, we reconstructed a fingerprint from the frozen files. It covers the ordered case keys, modes, rounds, client messages and supplied IDs before the server renders them. It excludes warm-ups and cannot establish what ran inside the server.

Run `.venv/bin/python -B tools/protocol.py` to compare the current reconstruction with that fingerprint. The [summary](../results/premises/summary.json) also identifies the code used for offline regrading, which can evolve separately from collection.
