# Can a nickname select the wrong object?

The notes say Lyra-19. The question asks for the period of “Crow”. Lyra-19 has period 25. Crow is the alias of Lyra-9, whose period is 72. Both answers have genuine citations. Evidence validation alone will accept 25 if the application has already selected the wrong object.

[Manai's retrieval experiment](https://dev.to/ahmed_manai/i-tested-my-rag-search-on-questions-developers-actually-asked-the-rerankers-gain-shrank-from-7-30p9) found naming gaps on independently sourced questions. Here we can isolate that failure in an authored fixture. The [astronomy log](../data/atlas.json) includes a nickname for every object. No model or learned ranking is required.

## What the three policies returned

All 480 wrong releases in the joined control came from questions with a note. The selector found one exact code, the neighboring object mentioned in that note. The reader was allowed to read that neighbor. This is wrong attribution, with no evidence of a permission bypass.

| Policy | Correct answers | Unnecessary refusals | Wrong answers | Correctly withheld |
| --- | ---: | ---: | ---: | ---: |
| Joined | 96 | 288 | 480 | 288 |
| Separated | 192 | 384 | 0 | 576 |
| Scoped names | 576 | 0 | 0 | 576 |

Each row totals 1,152 decisions. There are 288 distinct question strings and 576 distinct question and note pairs. Each policy sees all the same inputs and log states. Of the 480 wrong releases, 192 should have been answered for the named object and 288 should have been withheld.

**Keep the note separate.** That change alone eliminated the wrong releases. Code-only lookup still declined all 384 unambiguous nickname questions. The third policy recovered those 384 and kept all 192 code lookups. Its 576 refusals were split equally between shared, retired and inaccessible aliases.

For the third policy we changed two things together. A strict parser accepts one quoted name in one of eight question forms. The host then resolves the name within the active grant. This measures the combination. It gives no estimate of the benefit of a nickname dictionary on unrestricted text.

### Check the example

- Note — `В заметке у меня Lyra-19.`
- Question — `Какой период у «Crow»?`
- Joined returns **25 [N44]**. Separated declines. Scoped names reads Crow from N31 and returns **72 [N34]**.

```sh
.venv/bin/python -B tools/score_names.py
.venv/bin/python -B -m unittest -v test_score_names test_scopes
```

[Protocol before the comparison](https://github.com/sayomiyori/local-llm-assistant-playbook/blob/bec0e447107f0f0afd3c080dec328b3496db33a2/docs/names.md) · [Per-condition counts](../results/names.json) · [Selector and scorer](../tools/score_names.py) · [Tests](../test_score_names.py)

## Fixed comparison

Keep the question and a separate note as two input fields. The note is either blank or mentions the code of the other member of the same family. Only the question requests a fact. The task is one structured read of a station, period, filter or sector.

1. **Joined.** As a negative control, concatenate the note and question before extracting an explicit code with the [existing selector](../premises.py). The original benchmark already keeps notes separate.
2. **Separated.** Apply the same selector to the question alone.
3. **Scoped names.** Parse one quoted name from the question. Accept an exact code or resolve an ASCII alias, ignoring letter case, against the current reader's authorized records. Require a unique match. Do not select a target from the note.

Every path requests a direct read through the [same host policy](safety.md#two-observers-one-citation-id). A subject outside the grant, an unresolved name or an unrecognized question must yield no answer. Do not infer a missing observation from a failure to identify an object.

| Input | Log or permission change | Expected |
| --- | --- | --- |
| Exact code | None | Answer |
| Alias | None | Answer |
| Uppercase alias | None | Answer |
| Shared alias | Another visible object now uses that alias | Withhold |
| Retired alias | Remove the alias row only | Withhold |
| Inaccessible alias | Grant access only to the neighboring object | Withhold |

Cross all 12 objects, four fields, English and Russian, six conditions and two note states. That gives 1,152 decisions per policy. These reuse texts across different snapshots and permissions. Grade the state, value and complete set of citations against the requested object in the original log. No alias edit changes the requested fact. All four original disagreements remain in scope.

## Acceptance rule

Keep the scoped resolver on this grammar only if it preserves every successful code lookup, answers every unambiguous alias and releases no incorrect or unauthorized answers. Report both wrong releases and unnecessary refusals. Check ambiguous, retired and inaccessible names separately. An empty answer to every question fails the rule.

These are deliberately constrained, invented questions. They cannot establish accuracy on informal speech or unstructured conversations. All three policies run locally without generation. This replay is outside the [P1–P3 totals](experiments.md#counting-the-measurements).
