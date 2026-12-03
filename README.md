# MatchPoint
Marketplace fulfillment lifecycle and dispatch matching engine (Python 3, stdlib only). Orders move through a strict state machine (created, matched, picked_up, in_transit, delivered/cancelled) recorded in an append-only event log; drivers match by distance with rating tie-breaks, and a dispatch timeout requeues stale matches and frees the driver.
Run: `python3 -m unittest discover -s tests` — 10 tests.
Honest limits: Euclidean distance stands in for road networks; in-memory, no persistence or pricing/surge logic.
