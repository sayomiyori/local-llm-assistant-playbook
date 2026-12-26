# Experiment record

Copy this section into the [chronological log](experiments.md) after the evidence is ready. Keep historical results intact. Assign a new dataset version if the questions, targets or scoring policy change.

## YYYY-MM-DD · Short question

**Why this matters.** State the failure seen in a previous run or the uncertainty being tested.

**Hypothesis.** Name one expected change, the main metric and the regression that would rule it out.

**Setup.** Identify the model and license, weight format, draft, engine revision, device class, context, KV type, reasoning policy, output budget and concurrency. Keep the port and weight locations as placeholders.

**Control.** Link the exact baseline, dataset hash and scoring version. Note warm-ups, retries, cache state, run order and exclusions.

| Condition | Exact / total | Stable / cases | Bare JSON | p50 ms | p95 ms | Requests/s | Timeouts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | | | | | | | |
| Change | | | | | | | |

**Counterexample.** Link at least one failing question or describe a limitation that the test could not resolve.

**Decision.** Keep, reject or rerun. State the reason and what new evidence could change the decision.

**Artifact checks.** Include the command, outcome, tests, relative paths to closed-set results, and a note on any differences between the recorded and published environments.
