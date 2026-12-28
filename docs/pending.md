# Can a correct answer expire before display?

A reader asks for the period of Lyra-9. The system starts a read, supplies the matching record and prepares an answer. Before it can display the answer, the record disappears. The old citation is real and the value was right. What should the reader see?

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
