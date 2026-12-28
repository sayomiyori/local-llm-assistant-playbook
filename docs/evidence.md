# Does requiring citations stop wrong answers?

An offline replay of [1,440 archived answers](../results/refresh/trace.jsonl) from the [observation revision experiment](refresh.md). No new inference. We chose the checks after seeing that experiment.

## Requiring a nonempty citation lost 79 correct answers

The model saw a pair of objects and a question about the first or second. In the literal arm it received the original wording, with 519 exact answers and 201 errors. Each row below evaluates the same 720 proposals.

| Rule for display | Correct shown | Wrong shown | Correct blocked | Wrong blocked |
| --- | ---: | ---: | ---: | ---: |
| All cited IDs were supplied | 519 | 201 | 0 | 0 |
| Also require at least one ID | 440 | 173 | 79 | 28 |
| Check the selected fact | 519 | 0 | 0 | 201 |

All 79 lost answers correctly reported a missing observation. Another 173 errors still had at least one real citation. In the second arm the model received explicit object codes. All 720 answers were correct. Requiring a nonempty list would have dropped 144 of those.

For example, [O07 after a withdrawal](refresh.md#a-correct-citation-for-the-wrong-subject) asks about Mica-7. The two cited IDs, N10 and N63, really do disagree about the sector of Mica-7B. Neither tells us the sector of Mica-7.

## What the stronger check knows

1. The [existing resolver](../ordinals.py) interprets the displayed order and selects an object and field from the two visible turns.
2. The [checker](../evidence.py) validates source identity, compares the supplied rows to the current authorized snapshot and checks the requested object, field, state, value and complete citation set. The first failing check determines the reason. Of the 201 rejections, 160 cited another object and 41 failed the state check.
3. The [replay](../tools/replay.py) compares that decision with the original answer key. Neither the decision nor the resolver receives the key.

A blocked proposal still leaves a question unanswered. The check did **not** raise the model's score from 519 to 720. For this closed lookup task, the checker has enough information to answer directly. If a reader already selected a field in a structured interface, use the lookup and skip generation.

A mistaken selection, a missing source upstream or an incorrect authorized record can defeat this method. The replay covers a narrow bilingual grammar. It measures neither free-form entailment nor resistance to arbitrary instructions.

## Reproduce

```sh
.venv/bin/python -B tools/replay.py
.venv/bin/python -B -m unittest -q test_evidence test_replay
```

[Counts and input hashes](../results/refresh/support.json) · [Trust boundaries](safety.md) · [Original experiment](refresh.md)
