# Can an explicit object code fix a two-turn reference?

The [Q8 run](glimmer-q8.md) missed Q16 eleven times. The user lists two objects with similar names, then asks about the second one. A well-formed answer can cite real observations of the wrong object.

## Protocol fixed before measurement

Use six pairs from the fictional log. Reverse each pair, ask about either the first or the second object, and express each question in English and Russian. This gives 48 distinct two-turn prompts. Sixteen require a conflict response with both citations. The expected subjects and record IDs are declared separately from the text matcher in [ordinals.py](../ordinals.py).

Compare two versions of each question. The literal version keeps the ordinal. The resolved version replaces the ordinal phrase with an exact code from the first turn. Both versions use the same local lookup, records, system prompt and first turn. The resolver can see only the two user turns. It returns unrecognized or ambiguous requests unchanged. [Offline tests](../test_ordinals.py) include negation, an explicit ID, an extra turn and the original Q16 wording outside the new grammar.

The resolver intentionally accepts a narrow grammar. For example, “Compare Ibis-4 and Ibis-14” followed by “Read the alias of the second object” becomes a question about Ibis-14. This controlled intervention investigates the effect of explicit references. It does not measure free-form language coverage.

## Scoring and timing

Use the [Q8 Glimmer prefix configuration](glimmer-q8.md) on a single RTX 3090. Warm each mode once, then run one client for three shuffled rounds. The two versions of a question run next to each other, with equal first-slot counts. Keep all 288 attempts. Only a correct state, exact value and complete citation set pass. A timeout counts as a miss. Count pairs where resolution gains a correct answer, loses one, or leaves the result unchanged.

Include evidence selection, optional resolution, both local HTTP calls and output parsing in timing. Report median and nearest-rank p95 separately for each arm. The second version in a pair can share a warm prefix. Pair order is balanced, and the cache is not reset between calls. No browser timing is included.

```sh
.venv/bin/python -B -m unittest test_ordinals
.venv/bin/python -B ordinals.py --run runs/ordinals.jsonl --port 8080
```
