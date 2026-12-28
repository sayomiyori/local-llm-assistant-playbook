# Which lookups actually need a model?

P3, 28 December 2026. A measured follow-up to the [verified absence replay](absence.md#offline-controls). The earlier result used saved model outputs. P3 runs the application on the same questions again. This is a systems check on a known fixture.

## Both paths answered 864 of 864 requests

For one explicit, verified field, **use the direct lookup**. It matched every hybrid reply with no model requests. The hybrid also matched the earlier replay estimate on this fixture. It called Glimmer for 432 known facts and handled the 432 verified absences itself. It made no unsupported releases and withheld no answers.

| Host policy | Exact / 864 | Model requests | Median ms | p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Hybrid | 864 | 432 | 34.254 | 188.031 |
| Direct | 864 | 0 | 0.167 | 0.226 |

The hybrid median falls between two very different paths. In this even split, it averages the slowest local return and the fastest generation. Look at the subsets before choosing a latency budget.

| Path | Exact / 432 | Median ms | p95 ms |
| --- | ---: | ---: | ---: |
| Hybrid, present, Glimmer invoked | 432 | 125.832 | 188.703 |
| Hybrid, withdrawn, local return | 432 | 0.144 | 0.196 |
| Direct, present | 432 | 0.195 | 0.239 |
| Direct, withdrawn | 432 | 0.144 | 0.182 |

All 1,728 reads finished within one second. The server and model settings matched [P2](absence.md). A model request here means one generation, including its template call. Setup and the one generation used for warm-up are excluded.

The input contains 144 distinct strings, two versions of each selection and three rounds. The object and field are explicit and a trusted, complete in-memory log is available. These conditions make direct lookup particularly strong. The measurement says nothing about resolving an ambiguous question, interpreting prose, retrieving partial documents or the latency of a network data source.

[Measured reads](../results/routing/trace.jsonl) · [Scores](../results/routing/summary.json) · [Run manifest](../results/routing/run.json) · [Frozen source](https://github.com/sayomiyori/local-llm-assistant-playbook/tree/d6abc449b84a0dde4ad10b6df775e365a68e7079)

## Two policies

Both start with a complete synthetic log, a host-selected reader and the [same permission checks](safety.md#two-observers-one-citation-id). Both resolve the exact object and field from the visible text. The application sees no score key.

- **Hybrid** returns a confirmed absence directly. With one matching observation it asks Glimmer for one proposed answer and validates the reply at release. A timeout, malformed answer or rejected proposal remains a miss. There is no retry or replacement.
- **Direct** resolves the field locally without any generation. It uses the same snapshot and checks the result before release.

The two policies also preserve a disagreement in the [offline tests](../test_routing.py). The timed P2 fixture has no disputes. No policy may turn a failed or partial read into a missing fact.

## Before collection

Expect the hybrid path to bypass generation for all 432 withdrawals, retain all 432 correct known answers from the original P2 arm and release no unsupported claims. Prefer direct lookup if it has no lost answers against hybrid and uses fewer model calls. This only tests explicit, structured lookups.

Run every P2 case three times in the original arm's order. Alternate the first policy for each adjacent pair. Warm each policy once on the station of Mica-7. The measured workload is 864 requests per policy. Count every request, including rejected replies. Report model calls separately from requests. Exclude warm-up, fixture setup and grant construction. Time from parsing the question through the release decision. A model call includes both local HTTP requests. Keep the P2 runtime, temperature, cache and one request in flight.

Report median and nearest-rank p95 for each path. The hybrid distribution mixes direct and generated responses, so show the two subsets too. In-memory measurements exclude a remote data source, transport to a user interface and rendering.

```sh
.venv/bin/python -B -m unittest -q test_scopes test_routing
.venv/bin/python -B routing.py
.venv/bin/python -B routing.py --port 8080 --run runs/p3.jsonl
```

Only the last command contacts the running local model. See [the runner](../routing.py) and [runtime settings](premises.md#recorded-runtime).

Use `.venv/bin/python -B tools/score_routing.py --trace runs/p3.jsonl` to validate a new run. The [scorer](../tools/score_routing.py) repeats every decision with the saved, closed-set proposal in place of the model. A fabricated call count, modified release, missing answer label or extra field stops scoring. The verifier checks the route and outcome. It cannot independently remeasure elapsed time.

For the published run, execute `.venv/bin/python -B tools/score_routing.py` and `.venv/bin/python -B tools/protocol.py`. The P3 fingerprint includes the question and selected IDs for every read, with reconstructed client messages only where generation is scheduled. It reconstructs inputs from the collection revision. It cannot verify the server's internal processing.
