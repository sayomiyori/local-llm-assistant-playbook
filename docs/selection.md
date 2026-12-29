# Which reply belongs on screen?

A reader asks for the period of Mica-7, switches to Mica-7B and returns to Mica-7. Two replies can now name Mica-7 and cite N04. The first reply can still be wrong for the last selection.

The [reading room](../scopes.py) checks evidence and permissions before releasing an answer. The [pending read experiment](pending.md) tests changes before that release. Here the host has **already released** a reply. Delivery can take time, and the next request may still be waiting for a timer on the client.

## Protocol

Use the [fictional observations](../data/atlas.json) and a fresh room for every run. One reader can initially see Mica-7 and Mica-7B. A reads the period of Mica-7 (29 from N04). B reads the period of Mica-7B (47 from N09). S reads the sector of Mica-7 (West from N05).

Each pair of numbers gives the instant of selection and the duration of delivery after dispatch, in virtual milliseconds. For A* the host publishes a corrected period of 31 under the same ID before the selection. For B! the reader loses access before selecting B.

| Case | Selections and delays | Last result |
| --- | --- | --- |
| Single | A(0,90) | 29 |
| Burst | A(0,170) B(20,50) A(35,90) | 29 |
| Overtake | A(0,350) B(150,60) | 47 |
| Return | A(0,550) B(160,280) A*(310,70) | 31 |
| Field | A(0,400) S(150,80) | West |
| Denied | A(0,390) B!(150,50) | Unavailable |
| Tie | A(0,150) B(150,90) | 47 |

Run each case with trailing delays of 0, 40 and 120 ms. At one timestamp, process selections first, dispatches second and deliveries last. Keep only the newest unsent selection. In-flight replies can still arrive. The host resolves each dispatched read immediately and the simulated transport holds it until delivery. A rejected read has its own unavailable result.

## Decision rule

Clear the display as soon as the reader makes a choice. Compare three ways to accept a delivery.

1. Accept any reply.
2. Require the selected object and field to match.
3. Require the exact selection that issued the read, even when the reader returned to the same field.

Check the display after **every** event. Until the last selected read arrives it must remain pending. A visible reply must belong to that selection, including its value, state and citations. Count a run as failed if any intermediate display is stale, even if a later arrival repairs it. A denial must clear the prior result.

Report the number of dispatched reads and time from the final selection to its own delivery separately. These describe the cost of the timer. Measure both only on a policy that passes every display check. Treat a missing delivery as a failed run.

This replay checks ordering in one process. It cannot measure model speed, real network latency, typical user behavior or permission changes after the last selection. The host still needs its own [access checks](safety.md).
