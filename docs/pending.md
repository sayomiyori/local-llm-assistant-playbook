# Can a correct answer expire before display?

A reader asks for the period of Lyra-9. The system starts a read, supplies the matching record and prepares an answer. Before it can display the answer, the record disappears. The old citation is real and the value was right. What should the reader see?

## Results from 396 event pairs

The period in N34 was **72** when the application prepared the answer. After a withdrawal the old reply could no longer be shown. A new read found the field missing. When the reader lost access, the old reply was also cancelled, but a new read returned *unavailable*. The application had no basis for saying whether a period was still recorded.

The [replay](../tools/pending.py) released all 72 controls. It cancelled all 324 pending reads in the nine conditions that ended the old authorization or replaced the log. The 324 separate follow-up requests had four outcomes.

| What a fresh request returned | Count | Events |
| --- | ---: | --- |
| The same fact | 108 | Identical snapshot, unrelated edit or restored grant |
| A revised value with the same ID | 72 | Correction or a switch to the second log |
| Confirmed absence | 36 | Withdrawal |
| Unavailable | 108 | Revocation, incomplete refresh or malformed snapshot |

**Keep the cancellation check.** Reusing the prepared answer unconditionally would have returned 108 obsolete facts and 108 answers that the host could no longer verify or authorize. Another 108 cancelled answers still matched the new result. Those include 36 restored grants that still require a new authorization check. Events have equal weight by design.

[Protocol before replay](https://github.com/sayomiyori/local-llm-assistant-playbook/blob/f868951139703baf4bad26dd7bc72976e97e6e98/docs/pending.md) · [Per-event counts and hashes](../results/absence/pending.json) · [Checks against faulty policies](../test_pending.py)

```sh
.venv/bin/python -B tools/pending.py
.venv/bin/python -B -m unittest -q test_pending test_scopes
```

## Protocol

Replay the [P2 archive](../results/absence/trace.jsonl) in the [in-memory reading room](../scopes.py). Take the first round, original prompt, English, plain wording and present field for **every** P2 selection. Validate the entire schedule first. This leaves 36 replies, one per object and field. Each must have been correct when prepared. Stop if that premise fails. The other repetitions are no additional evidence for this test.

For each reply, start with a clean room and exactly one pending read of the selected field. Insert one host event between selection and release. Attempt to release the saved reply once. For comparison, simulate a separate request with a fresh authorization check, even if the host withheld the original answer. Never retry a cancelled operation automatically.

| Event | Old handle | Expected result of a new request |
| --- | --- | --- |
| No change | Valid | Original value |
| Replace another log | Valid | Original value |
| Republish the same snapshot | Cancelled | Original value |
| Withdraw an unrelated field in the same log | Cancelled | Original value |
| Revoke and restore the same grant | Cancelled | Original value |
| Correct a value under the same ID | Cancelled | Revised value |
| Change the reader's log, preserving the ID | Cancelled | Revised value |
| Withdraw the selected field | Cancelled | Verified absence |
| Revoke access | Cancelled | Unavailable |
| Publish an incomplete snapshot | Cancelled | Unavailable |
| Publish duplicate observations outside the contract | Cancelled | Unavailable |

### Decision rule

Require every control to pass and every cancelled handle to fail closed, including those where a new request would return the same answer. Check the new result against the explicit edit to the source, independently of the release decision. A denied or failed read must never become a missing observation. Count three outcomes among cancellations separately. The user can still obtain the same fact, the current result differs, or the source is unavailable.

The [host policy](safety.md#two-observers-one-citation-id) invalidates an entire log on publication. This deliberately sacrifices some in-flight answers. A changed grant always ends a pending operation, even when it later names the same objects. An ID, a matching value or a user note cannot extend that operation.

This is a deterministic check of event order in one process. It cannot establish thread safety, database isolation, authentication or the real frequency of refreshes. It adds no questions or model calls to the [inference totals](experiments.md#counting-the-measurements).

After the host releases the answer, a reader can still select another object before the reply arrives. The [delivery replay](selection.md) checks which reply the client should show.
