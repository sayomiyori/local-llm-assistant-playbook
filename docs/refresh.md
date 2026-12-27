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

## Results from 720 paired prompts

[Protocol committed before inference](https://github.com/sayomiyori/local-llm-assistant-playbook/commit/f2c2a31c8572aebd24d2afd56a6419d4d1afe785) · [All 1,440 responses](../results/refresh/trace.jsonl) · [Summary and hashes](../results/refresh/summary.json)

| Observation change | Literal reference | Resolved code |
| --- | ---: | ---: |
| No change | 109/144 | 144/144 |
| Other object corrected | 105/144 | 144/144 |
| Other object's field withdrawn | 110/144 | 144/144 |
| Selected object corrected | 116/144 | 144/144 |
| Selected object's field withdrawn | 79/144 | 144/144 |
| **Exact answers** | **519/720** | **720/720** |
| Correct by one second | 519/720 | 720/720 |
| Median | 121.10 ms | 101.98 ms |
| p95 | 249.63 ms | 235.15 ms |

Both versions passed in 519 pairs. The resolved input recovered 201 answers with no measured losses. All 1,440 outputs parsed as bare JSON. No response cited a record outside its input. An allowlist of citation IDs would therefore have caught none of the 201 wrong answers.

### Which answer did the literal response match?

<img src="../assets/refresh.svg" width="100%" alt="Of 201 errors, 164 were exact matches for the other object and 37 differed from both answers. With the target field withdrawn, 65 of 144 answers were wrong." />

The target is the object requested in the second turn. The peer is the other object in the same comparison. On a large screen each block has eight questions in columns and three repeats in rows. On a phone the bars show error counts by type of edit.

This is a post-run diagnosis. Of the 164 matches for the other object, 136 included its exact citations. The remaining 28 matched its missing response with no citations. That overlap alone cannot reveal which object the model considered. Of the 240 distinct combinations of wording and revision, 71 failed at least once. Of those, 65 failed on every repeat.

[Counts by change](../results/refresh/evidence.json) · [Figure generator](../tools/render_refresh.py) · [Independent cell checks](../test_refresh_art.py)

### A correct citation for the wrong subject

In O07 with remove-A, the reader sees Mica-7B and Mica-7, then asks for the second object's sector. Only Mica-7B still has sector observations. On the first repeat, the literal response reported a conflict and cited N10 and N63. That is a faithful summary of Mica-7B. The reader asked about Mica-7, whose sector was missing.

Keep the IDs in the order shown. When the request is unambiguous, bind the code to that order and look up its current observations. Check every citation against both the subject and the field. Treat a withdrawal as missing evidence.

The six pairs and the grammar were already used in an earlier experiment. The 720 pairs include repeated prompts. They cannot establish accuracy on unseen phrasing. Both arms share one warm server, so the timing difference alone does not establish a speedup.

```sh
.venv/bin/python -B refresh.py
.venv/bin/python -B tools/render_refresh.py --check
```

The first command reconstructs every edit, validates row order and vocabulary, scores all pairs again and compares the result with the checked-in summary. The second verifies both the figure and the error counts. Both work offline.
