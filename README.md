# MatchPoint

A marketplace fulfillment lifecycle and dispatch matching engine. Orders move through a strict state machine, drivers are matched by distance with rating tie-breaks, and a dispatch timeout requeues stale matches so orders do not sit with an unresponsive driver. Every transition is recorded in an append-only event log.

## What it does

- **Strict order lifecycle** — orders move through created, matched, picked_up, in_transit, and delivered, with cancellation allowed before delivery. Any transition outside the allowed set raises `IllegalTransition`.
- **Dispatch matching** — matching picks the nearest available driver to the pickup point; ties break by higher rating, then driver id, so results are deterministic. Busy drivers are never matched twice.
- **Dispatch timeout and requeue** — a periodic `tick` expires matches older than the dispatch timeout (120 seconds by default): the driver is freed and the order returns to created, ready to be rematched, including to a different driver.
- **Driver availability tracking** — drivers are marked busy on match and freed on delivery, cancellation, or timeout.
- **Append-only event log** — every state change is recorded with its timestamp, and a per-order history can be replayed from the log.

## Tech stack

- Python 3, standard library only (`math`). No dependencies, no build step.

## How to run it

The engine is a class driven by explicit timestamps, which keeps it deterministic and easy to test:

```python
from matchpoint import Fulfillment

f = Fulfillment(dispatch_timeout_s=120)
f.add_driver("d1", loc=(0, 0), rating=4.9)
f.create_order("o1", pickup=(1, 1), now=0)
f.match("o1", now=1)                    # returns the matched driver id
f.advance("o1", "picked_up", now=30)
f.advance("o1", "in_transit", now=60)
f.advance("o1", "delivered", now=600)
f.history("o1")                         # full transition history
```

## Tests

```bash
python3 -m unittest discover -s tests
```

10 tests, all passing. They cover nearest-driver matching, busy-driver exclusion, no-driver-available, illegal transition rejection, the full lifecycle, driver freeing on delivery and cancellation, timeout requeue and rematch, and event history.

## Limitations

- Distance is Euclidean; it stands in for real road-network routing.
- State is in memory only; there is no persistence.
- No pricing, surge, or payments logic. The lifecycle and matching semantics are the subject.
