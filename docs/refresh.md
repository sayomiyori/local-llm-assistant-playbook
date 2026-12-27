# Which object is still second after a refresh?

Suppose a reader sees Mica-7 followed by Mica-7B. They ask for the sector of the second object. Before the question arrives, the log can change in two ways. The object list can be sorted again. An observer can also correct or withdraw a reading.

The reference still points to Mica-7B. The answer depends on its current observations.

## A case you can check by hand

| Version of the log | Evidence for Mica-7B | Expected answer |
| --- | --- | --- |
| Original | N10 East, N63 South | Conflict with both citations |
| Corrected | N10 Zenith | Zenith, citing N10 |
| Withdrawn | Other fields still exist | Missing, no citations |

These are separate, invented snapshots. The corrected record supersedes the earlier disagreement. If the rows change order, looking up position two again would select Mica-7 instead. A stored answer has a different failure mode. Its object is still right, but its evidence can be obsolete.

## Fixed design

Start with the [48 two-turn prompts](ordinal-protocol.md). Each comparison lists two object codes. Treat that first turn as the order the reader saw. Keep the field and the wording of both turns fixed.

For each of six pairs use five independent versions of the observations. Keep both objects unchanged, amend A, amend B, withdraw the field on A, or withdraw it on B. Here A and B follow the [canonical pair definition](../ordinals.py), independent of the order in the question. A revision updates the first matching ID and retires other observations for the same object and field. A withdrawal removes that field only. The replacement values are declared in [refresh.py](../refresh.py). The original log is immutable.

### Offline controls

For each of the 240 prompt and evidence combinations, keep or reverse the list order. Assume a correctly parsed rank for all three policies. Count a pass only when the chosen subject, answer state, literal value and source IDs agree. These 480 checks use exact lookups.

| Policy | Order kept | Order reversed | Total |
| --- | ---: | ---: | ---: |
| Reuse the saved answer | 144/240 | 144/240 | 288/480 |
| Read the same rank in the new list | 240/240 | 0/240 | 240/480 |
| Bind the displayed code and read current evidence | 240/240 | 240/240 | 480/480 |

The ratios follow from the balanced edits. They describe this construction and give no estimate of real refresh frequencies.

### Paired local model test

Compare the literal ordinal with the [narrow resolver](../ordinals.py) that substitutes the code from the first turn. Each pair gets the same current records, first turn and system instructions. Only the two user turns and observation rows reach the model. The wording, expected state and changed side are not used to select evidence. As list order after the reference cannot change either model input, there is no duplicate model call for reversed order.

Run Glimmer with the [Q8 prefix setup](glimmer-q8.md), one client and three shuffled repeats. That is 240 prompts with revisions × 3 rounds × 2 arms, or 1,440 measured attempts. Each arm leads in half the pairs. Two warm-ups are excluded. Local timing starts after selecting the current records, before formatting the request. It includes resolution when enabled, both HTTP calls and output parsing. Report median and nearest-rank p95. Adjacent calls can share a warm prefix.

Require an exact state, value and complete citation set. Keep timeouts and parse failures in the denominator. Separately report incorrect outputs equal to the old answer, and citations to IDs absent from the current input. Those counts can overlap. A match with an older answer does not establish how the model arrived at it. Every request starts with the current evidence and the two user turns. No earlier assistant answer is shown.

```sh
.venv/bin/python -B -m unittest test_refresh
.venv/bin/python -B refresh.py --controls
.venv/bin/python -B refresh.py --run runs/refresh.jsonl --port 8080
```

[Protocol tests](../test_refresh.py) verify the six pairs, 30 evidence snapshots, all 240 target states, paired order and output vocabulary. The offline controls require no running model.
