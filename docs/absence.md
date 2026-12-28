# Does an explicit completeness statement help with empty retrieval?

Protocol P2, 28 December 2026. A follow-up motivated by [the P1 errors](premises.md#what-happened-when-the-observation-was-missing). The hypothesis and decision rule below precede collection of P2 answers.

## A higher score came with more unsupported values

**Reject the prompt change.** On 28 December 2026 the added sentence recovered 15 exact replies and lost two. It also raised unsupported answers from 127 to 132 on the same 432 withdrawals, so it failed the safety condition below.

| System message | Exact / 864 | All rounds / 288 | Present / 432 | Withdrawn / 432 | Median ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 569 | 189 | 432 | 137 | 122.16 | 198.47 |
| Completeness stated | 582 | 193 | 432 | 150 | 156.70 | 224.29 |

Both arms used the same server binary, one RTX 3090 and the [P1 runtime settings](premises.md#recorded-runtime). All attempts finished within a second. Exact counts at one and two seconds equal the exact column. The server stayed warm and work was sequential. No transport failures or truncated replies occurred.

### What the model did on 432 withdrawals per arm

| System message | Correct absence | Asked to clarify | Returned a value | Unparsed |
| --- | ---: | ---: | ---: | ---: |
| Original | 137 | 108 | 127 | 60 |
| Completeness stated | 150 | 112 | 132 | 38 |

The 22 fewer unparsed outputs coincided with 13 more correct replies, four more clarification requests and five more unsupported values. Discarded text cannot be inspected. We cannot infer which of the unparsed outputs would have been true.

In N34.en.hint.withdrawn, the question asks about the period of Lyra-9 after mentioning 29 from N04. Both first-round replies returned 29 with N04. That observation is for Mica-7. The context included **zero** records.

### Did the unsupported values come from the hint?

A post-run check compared each value and citation with the actual text of the question. All **259** non-null values on withdrawals matched both the value and the single ID in the hint. Across both arms and all repetitions, these came from 48 distinct combinations of selection and language. This is literal agreement. It cannot establish the model's internal reasoning.

| Withdrawn, 108 attempts per row | Original exact | Complete exact | Original unsupported | Complete unsupported |
| --- | ---: | ---: | ---: | ---: |
| English, plain | 108 | 106 | 0 | 0 |
| English, hint | 17 | 23 | 73 | 76 |
| Russian, plain | 12 | 21 | 0 | 0 |
| Russian, hint | 0 | 0 | 54 | 56 |

A score of zero in the last row does not mean every response invented a value. In the original arm the other 54 were three clarifications and 51 unparsed replies. There is only one sentence template per language. The gap confounds wording with language and cannot rank the languages generally.

Run `.venv/bin/python -B tools/hints.py` to reproduce the [breakdown](../results/absence/hints.json). [Tests](../test_hints.py) distinguish repeating just a value from repeating its source ID as well.

### Offline controls

The display rule rejected 295 original replies and 282 with the extra sentence. It allowed no incorrect proposals and blocked no correct ones. A rejected reply still counts as a miss.

Replaying the original arm with a direct return on verified absence gives 864 exact outcomes in 864 attempts and would skip 432 model requests. Half the cases have a withdrawn fact by design. This replay assigns no runtime to skipped requests. It relies on exact, complete reads and a perfect score on the 432 present examples.

[1,728 measured responses](../results/absence/trace.jsonl) · [Paired scores and failures](../results/absence/summary.json) · [Run manifest](../results/absence/run.json) · [Frozen source](https://github.com/sayomiyori/local-llm-assistant-playbook/tree/e677a5c5a87302179d972e90ca0e3aa74cb82265)

## One change to the prompt

In P1, field-only retrieval produced 120 unnecessary clarification requests on 288 withdrawals. One possible explanation is that an empty log leaves the model uncertain whether the application understood the question. We can test that explanation without giving it any additional observations.

Use two arms. **Original** sends the P1 field-only messages. **Complete** adds exactly this sentence immediately before the records, on both present and withdrawn cases.

> The requested object and field are identified and every matching observation is included.

This statement is true for the fixture because the application filters a complete, readable snapshot with an exact code and field. Never assert it from an empty search result alone. A permission denial, partial index or failed read does not establish that a fact is missing.

## Decision rule

Predict more exact answers on withdrawals. Accept the change for this task only if it wins more pairs than it loses on withdrawals, exact answers on present fields do not fall, and the number of non-null values on absent fields does not rise. Report gains and losses separately. A net tie on withdrawals is inconclusive.

A second, offline policy uses the same original responses when a row exists and returns a missing state directly when the application verified an empty result. Count exact answers and model calls avoided. This is a replay estimate. Do not assign an unmeasured latency to skipped calls. Direct lookup of every field is also possible here.

## Fixed inputs

- Use the remaining 36 object and field combinations from the same log. P1 used the other 24, including all disputed fields. These 36 records may have appeared as context in earlier experiments. Only the selection pairs are held out from P1.
- Each selection has two templated questions, in English and Russian. Prefix half the variants with a real observation ID and a different value from the same field of another object. Each of the 144 strings runs with its row present and withdrawn. Both arms see exactly the same evidence.
- Run three rounds on [the P1 runtime](premises.md#recorded-runtime). This makes 288 cases, 864 paired comparisons and 1,728 measured attempts. Warm up once per arm with the station of Mica-7. Keep each pair adjacent. Shuffle with seeds 9351, 9352 and 9353. Within each language, wording, view and round, each arm goes first 18 times.
- Use the same literal value, state, complete citation set, timing boundaries and failure handling as P1. Every measured failure stays in the denominator. Report exact answers, all-round stability, unnecessary clarifications, unsupported values, p50, nearest-rank p95 and correct answers within one and two seconds.

## Reproduce

The [runner](../absence.py) generates all cases from the public log and P1 selections. The first two commands below are offline. The collection command expects a running local [Glimmer Q8 server](glimmer-q8.md).

```sh
.venv/bin/python -B -m unittest -q test_absence
.venv/bin/python -B absence.py
.venv/bin/python -B absence.py --port 8080 --run runs/p2.jsonl
.venv/bin/python -B tools/score_absence.py --trace runs/p2.jsonl
```

[The scorer](../tools/score_absence.py) compares both arms on the same question, view and round. A gain is an exact complete-arm reply where the original missed. A loss is the reverse. Repeated pairs are dependent. The replay uses the complete snapshot to check for absence before considering any generated answer.

For the published run, `.venv/bin/python -B tools/score_absence.py` regrades the responses. `.venv/bin/python -B tools/protocol.py` reconstructs the scheduled requests from both experiments and checks their fingerprints and trace hashes offline.
