import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from matchpoint import Fulfillment, IllegalTransition

class T(unittest.TestCase):
    def setUp(self):
        self.f = Fulfillment(dispatch_timeout_s=120)
        self.f.add_driver("d_far", (10, 10), 4.9)
        self.f.add_driver("d_near", (1, 1), 4.5)
        self.f.create_order("o1", (0, 0), now=0)
    def test_nearest_driver_matched(self):
        self.assertEqual(self.f.match("o1", now=1), "d_near")
        self.assertEqual(self.f.state("o1"), "matched")
    def test_busy_driver_not_rematched(self):
        self.f.match("o1", now=1)
        self.f.create_order("o2", (0, 0), now=2)
        self.assertEqual(self.f.match("o2", now=3), "d_far")
    def test_no_driver_available(self):
        self.f.match("o1", now=1)
        self.f.create_order("o2", (0, 0), now=2); self.f.match("o2", now=3)
        self.f.create_order("o3", (0, 0), now=4)
        self.assertIsNone(self.f.match("o3", now=5))
    def test_illegal_transition_rejected(self):
        with self.assertRaises(IllegalTransition): self.f.advance("o1", "delivered", now=1)
    def test_full_lifecycle(self):
        self.f.match("o1", now=1)
        self.f.advance("o1", "picked_up", now=10)
        self.f.advance("o1", "in_transit", now=20)
        self.f.advance("o1", "delivered", now=30)
        self.assertEqual(self.f.state("o1"), "delivered")
    def test_delivery_frees_driver(self):
        self.f.match("o1", now=1)
        self.f.advance("o1", "picked_up", now=10); self.f.advance("o1", "in_transit", now=20); self.f.advance("o1", "delivered", now=30)
        self.f.create_order("o2", (0, 0), now=40)
        self.assertEqual(self.f.match("o2", now=41), "d_near")
    def test_timeout_requeues(self):
        self.f.match("o1", now=0)
        self.assertEqual(self.f.tick(now=121), ["o1"])
        self.assertEqual(self.f.state("o1"), "created")
    def test_timeout_rematch_other_driver(self):
        self.f.match("o1", now=0)
        self.f.tick(now=200)
        did = self.f.match("o1", now=201)
        self.assertIn(did, ("d_near", "d_far"))
    def test_history_recorded(self):
        self.f.match("o1", now=1)
        h = self.f.history("o1")
        self.assertEqual(h, [("none", "created"), ("created", "matched")])
    def test_cancel_frees_driver(self):
        self.f.match("o1", now=1)
        self.f.advance("o1", "cancelled", now=5)
        self.f.create_order("o2", (0, 0), now=6)
        self.assertEqual(self.f.match("o2", now=7), "d_near")
if __name__ == "__main__": unittest.main()
