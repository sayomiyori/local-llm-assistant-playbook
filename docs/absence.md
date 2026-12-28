# Does an explicit completeness statement help with empty retrieval?

Protocol P2, 28 December 2026. A follow-up motivated by [the P1 errors](premises.md#what-happened-when-the-observation-was-missing). The hypothesis and decision rule below precede collection of P2 answers.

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
