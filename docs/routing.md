# Which lookups actually need a model?

P3, 28 December 2026. A measured follow-up to the [verified absence replay](absence.md#offline-controls). The earlier result used saved model outputs. P3 runs the application on the same questions again. This is a systems check on a known fixture.

## Two policies

Both start with a complete synthetic log, a host-selected reader and the [same permission checks](safety.md#two-observers-one-citation-id). Both resolve the exact object and field from the visible text. The application sees no score key.

- **Hybrid** returns a confirmed absence directly. With one matching observation it asks Glimmer for one proposed answer and validates the reply at release. A timeout, malformed answer or rejected proposal remains a miss. There is no retry or replacement.
- **Direct** resolves the field locally without any generation. It uses the same snapshot and checks the result before release.

The two policies also preserve a disagreement in the [offline tests](test_routing.py). The timed P2 fixture has no disputes. No policy may turn a failed or partial read into a missing fact.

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
