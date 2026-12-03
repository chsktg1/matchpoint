"""MatchPoint: marketplace fulfillment lifecycle + dispatch matching engine.
Orders move through a strict lifecycle; drivers are matched by distance and
rating with a dispatch timeout that requeues the order for rematching.
All state transitions are recorded in an append-only event log.
Python 3 standard library only."""
import math

TRANSITIONS = {
    "created": {"matched", "cancelled"},
    "matched": {"picked_up", "created", "cancelled"},   # matched->created = driver timeout requeue
    "picked_up": {"in_transit", "cancelled"},
    "in_transit": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}

class IllegalTransition(Exception): pass

def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

class Fulfillment:
    def __init__(self, dispatch_timeout_s=120):
        self.orders = {}
        self.drivers = {}
        self.events = []
        self.timeout = dispatch_timeout_s

    def add_driver(self, did, loc, rating):
        self.drivers[did] = {"loc": loc, "rating": rating, "busy": False}

    def create_order(self, oid, pickup, now):
        self.orders[oid] = {"state": "created", "pickup": pickup, "driver": None, "matched_at": None}
        self.events.append((oid, "none", "created", now))

    def _set_state(self, oid, new, now):
        o = self.orders[oid]
        if new not in TRANSITIONS[o["state"]]:
            raise IllegalTransition(f"{o['state']} -> {new}")
        self.events.append((oid, o["state"], new, now))
        o["state"] = new

    def match(self, oid, now):
        """Nearest available driver; ties broken by higher rating, then id."""
        o = self.orders[oid]
        cands = [(distance(o["pickup"], d["loc"]), -d["rating"], did)
                 for did, d in self.drivers.items() if not d["busy"]]
        if not cands: return None
        cands.sort()
        did = cands[0][2]
        self._set_state(oid, "matched", now)
        o["driver"] = did; o["matched_at"] = now
        self.drivers[did]["busy"] = True
        return did

    def tick(self, now):
        """Expire stale matches: driver freed, order requeued to created."""
        requeued = []
        for oid, o in self.orders.items():
            if o["state"] == "matched" and now - o["matched_at"] > self.timeout:
                self.drivers[o["driver"]]["busy"] = False
                o["driver"] = None; o["matched_at"] = None
                self._set_state(oid, "created", now)
                requeued.append(oid)
        return requeued

    def advance(self, oid, new, now):
        o = self.orders[oid]
        self._set_state(oid, new, now)
        if new in ("delivered", "cancelled") and o["driver"]:
            self.drivers[o["driver"]]["busy"] = False
            o["driver"] = None

    def state(self, oid): return self.orders[oid]["state"]
    def history(self, oid): return [(f, t) for (o, f, t, _) in self.events if o == oid]
