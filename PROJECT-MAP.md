# Repository map

[English](README.md) · [Русский](README.ru.md) · [Setup](docs/setup.md) · [Experiments](docs/experiments.md)

## Read the evidence

1. [Method](docs/method.md) defines the claims, measurements and limits.
2. [Data](data/atlas.json) contains 64 fictional observations. [Questions](data/questions.json) contains 32 bilingual test cases and their expected outputs.
3. [Runtime profiles](profiles.json) describe the four configurations. [Runner](atlas.py) prepares messages, queries only a local endpoint and grades the output.
4. [Summary](results/summary.json) contains timing, error counts, case stability and hashes. [Per-question CSV](results/cases.csv) has one line per profile, context mode, concurrency and question.
5. The four measured traces are [Qwen4](results/qwen4.jsonl), [Glimmer](results/glimmer.jsonl), [Glimmer prefix](results/glimmer-fast.jsonl) and [Qwen3](results/qwen3.jsonl). Each has 384 closed-set measurements.
6. [Tests](test_atlas.py), [verification](tools/verify.py) and [chart generation](tools/render.py) are independent of a running model.
7. [Glimmer Q8](docs/glimmer-q8.md) covers a separate 384-attempt run. The [comparison tool](tools/glimmer_q8.py) checks it against the original prefix trace. The plots below still describe the initial four profiles.
8. [Two-turn reference resolution](docs/ordinal-protocol.md) compares 144 paired attempts with unchanged records. [The runner](ordinals.py) saves only closed-set fields. [Tests](test_ordinals.py) check resolver controls, evidence identity and pairing.
9. [Changing observations](docs/refresh.md) separates list order from fresh evidence. [The runner](refresh.py) compares literal and resolved follow-ups with identical evidence. [Tests](test_refresh.py) also cover the three offline policies.

## Trace a missing fact

Start with `.venv/bin/python -B tools/inspect_case.py N34.en.hint.withdrawn`. The [case viewer](tools/inspect_case.py) shows Glimmer repeating an unsupported value in P2 and both P3 policies returning a verified absence. Use `--both-languages` to align English and Russian observations by mode and repetition. [More examples](docs/faq.md#how-can-i-inspect-one-failure-without-downloading-a-model).

| Question | Experiment | Code | Saved evidence |
| --- | --- | --- | --- |
| What does a citation prove? | [Replay](docs/evidence.md) | [Display rule](evidence.py) and [analysis](tools/replay.py) | [Three policies](results/refresh/support.json) |
| What may an observer read? | [Scope boundaries](docs/safety.md) | [Reading room](scopes.py) | [Offline controls](test_scopes.py) |
| What happens to a pending reply? | [Eleven events](docs/pending.md) | [Offline replay](tools/pending.py) | [Release and fresh-read counts](results/absence/pending.json) |
| Which reply belongs on screen? | [Seven selection sequences](docs/selection.md) | [Delivery order](tools/selection.py) | [Display checks](test_selection.py) |
| Which edition did the buyer choose? | [Two pickup locations](docs/pickup.md) | [Rank and inventory](tools/pickup.py) | [Order and expiry checks](test_pickup.py) |
| Does the budget cover both sets? | [Two field sets](docs/buyer.md) | [Buyer updates](tools/buyer.py) | [Budget, cover and quantity checks](test_buyer.py) |
| Which chart costs less now? | [Two pocket charts](docs/comparison.md) | [Edition comparison](tools/comparison.py) | [Order, stock and price checks](test_comparison.py) |
| Did a holdout question appear in training? | [Dialogue split](docs/dialogue-split.md) | [Compare user turns](tools/split_check.py) | [Input and overlap checks](test_split_check.py) |
| Which object does a nickname identify? | [Alias study](docs/names.md) | [Selector and scoring](tools/score_names.py) | [Per-condition counts](results/names.json) |
| How much context helps? | [P1](docs/premises.md) | [Runner](premises.py) and [scorer](tools/score_premises.py) | [Scores](results/premises/summary.json) and [errors](results/premises/errors.json) |
| Can one sentence fix it? | [P2](docs/absence.md) | [Runner](absence.py) and [scorer](tools/score_absence.py) | [Scores](results/absence/summary.json) and [hint matches](results/absence/hints.json) |
| Which calls can we skip? | [P3](docs/routing.md) | [Runner](routing.py) and [scorer](tools/score_routing.py) | [Reads](results/routing/trace.jsonl) and [scores](results/routing/summary.json) |

Run `.venv/bin/python -B tools/check.py` for the [full offline suite](tools/check.py). Each P1–P3 results directory contains a collection manifest, a closed-set trace and a summary from regrading. [Protocol checks](tools/protocol.py) reconstruct the scheduled requests. The [P1 chart](assets/premises.svg) has a separate [renderer](tools/render_premises.py) and [per-mark tests](test_premises_art.py).

## Read or update the charts

The [plot guide](docs/experiments.md#reading-the-plots) explains the p95 comparison, correct-by-deadline plot and question map. [render.py](tools/render.py) validates the traces and builds the three plots, cover and four linked badges locally with the Python standard library. Run `.venv/bin/python tools/render.py` from the repository root to regenerate them. Run `.venv/bin/python tools/render.py --check` to detect stale SVGs. [Artwork tests](test_artwork.py) check the figures and the links in both READMEs.

The [repository preview](assets/share.svg) shows the same 208 questions in all three retrieval settings. Each horizontal triplet represents three attempts at one question. The [renderer](tools/render_share.py) regrades the P1 trace before it draws the marks. Run `.venv/bin/python -B tools/render_share.py --check` to verify the SVG. Export at 1280 × 640 for a PNG link preview.

The [observation revision figure](docs/refresh.md#which-answer-did-the-literal-response-match) has its own [generator](tools/render_refresh.py). Run `.venv/bin/python -B tools/render_refresh.py --check` to validate all 720 cells and the [post-run breakdown](results/refresh/evidence.json). The [figure tests](test_refresh_art.py) compare each cell with the paired question for the opposite position.

[Wording stability](docs/wording.md) groups the published trace by subject and evidence version. Run `.venv/bin/python -B tools/wording.py` for an offline check of the [matched results](results/refresh/wording.json). [Tests](test_wording.py) cover directional counts, trace completeness and truncated answers.

## Follow an experiment

A result belongs to one configuration, corpus revision and scoring contract. [The lab notebook](docs/experiments.md) records the question, evidence, counterexample and decision. Use the [run template](docs/run-template.md) to add a stage. Never silently replace a failed configuration or change an existing target to make it pass.

A dataset revision needs a new ID, a short description of the change, fresh results and a separate comparison table. Keep the sources invented and the saved values within the declared vocabulary. Do not include machine-specific paths, access details, unrelated conversations, model weights or unfiltered diagnostics.

For implementation questions start with [the FAQ](docs/faq.md). For trust boundaries see [the grounding checklist](docs/safety.md).
