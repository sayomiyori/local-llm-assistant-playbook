# Can the same observation survive four phrasings?

A log says Mica-7 was in the West sector. Ask for the first object after listing Mica-7 and Mica-7B. Glimmer answered correctly in all three English and all three Russian repeats. Put Mica-7 second and ask for the second object. It missed all six, with the same observations and the same target.

| Mica-7 sector, original log | English | Russian |
| --- | ---:| ---:|
| Mica-7 listed first, ask for the first object | 3/3 | 3/3 |
| Mica-7 listed second, ask for the second object | 0/3 | 0/3 |

This is a post-run analysis of [1,440 published attempts](../results/refresh/trace.jsonl) from the [Glimmer observation revision experiment](refresh.md). No additional inference was run.

## Hold the answer fixed

Group trials by subject, field and evidence revision. Each of the 12 subjects has one field and five versions of the evidence. For each of these 60 groups, check all four forms and all three rounds. The original scorer requires the right state, exact value and complete set of source IDs.

| Denominator | Literal ordinal | Explicit object code |
|---|---:|---:|
| Exact individual attempts | 519/720 | 720/720 |
| All four forms correct in the same round | 46/180 | 180/180 |
| All four forms correct in all three rounds | 12/60 | 60/60 |

The last row is a stricter question than average accuracy. One failed answer makes a group incomplete. For this log, every group with literal references had at least three correct answers. Picking the best phrasing would give a misleading 60/60.

## Where the result flipped

Keep the target, field, evidence and repeat fixed. For the language comparison, also hold position fixed. For the position comparison, hold language fixed and reverse the displayed pair together with the requested rank. That changes two text spans at once.

| Matched variants | Both right | Left only | Right only | Both wrong |
|---|---:|---:|---:|---:|
| English / Russian | 220 | 17 | 62 | 61 |
| First / second | 165 | 75 | 114 | 6 |

The literal score changed in 79 of 360 language pairs and 189 of 360 position pairs. Both rows reuse the same 720 attempts. They cannot be added or treated as independent samples. Comparing positions measures sensitivity to the joint change of list order and wording. It cannot identify which text span caused a miss.

For an evaluation of your own, write down the intended subject before generating equivalent questions. Verify that every form has the same source rows and target. Report the average and the count that passed every form, then look at cases where one version succeeded. Here the exact-code resolver saw only two templated turns. The result is limited to this grammar, these six pairs and this run.

## Reproduce offline

```sh
.venv/bin/python -B refresh.py
.venv/bin/python -B tools/wording.py
.venv/bin/python -B -m unittest test_wording
```

[Counts by subject and revision](../results/refresh/wording.json) · [Scorer](../tools/wording.py) · [Tests](../test_wording.py)

The scorer checks the original trace digest and validates all 1,440 scheduled rows before grouping them. A missing row invalidates the run. A recorded timeout or truncated response contributes a failure.
