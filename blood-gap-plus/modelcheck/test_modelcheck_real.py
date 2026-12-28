"""Tests for modelcheck_real.py. Run: python3 test_modelcheck_real.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelcheck_real as mc

HERE = os.path.dirname(os.path.abspath(__file__))


def read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return fh.read()


class Airlock(unittest.TestCase):
    def test_safe_airlock_proven(self):
        r = mc.check_model(read("airlock_safe.scargox"))
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["reachable_state_names"],
                         ["both_closed", "inner_open", "outer_open"])
        self.assertEqual(r["unreachable_states"], ["both_open"])
        self.assertEqual(r["transitions_explored"], 12)  # 3 states x 4 events

    def test_buggy_airlock_shortest_counterexample_with_proof(self):
        src = read("airlock_buggy.scargox")
        r = mc.check_model(src)
        self.assertFalse(r["ok"])
        self.assertEqual(r["bad_state_name"], "both_open")
        self.assertEqual(len(r["counterexample"]), 2)  # shortest possible
        self.assertEqual([h["event_name"] for h in r["counterexample"]],
                         ["open_inner", "open_outer"])
        proof = mc.verify_counterexample(src, r)
        self.assertTrue(proof["verified"], proof)
        self.assertTrue(proof["invariant_broken"])
        self.assertEqual(proof["final_state_name"], "both_open")

    def test_tampered_counterexample_fails_proof(self):
        src = read("airlock_buggy.scargox")
        r = mc.check_model(src)
        r["counterexample"][1]["to"] = 0  # lie about where the step lands
        self.assertFalse(mc.verify_counterexample(src, r)["verified"])

    def test_reachability_witness(self):
        src = read("airlock_safe.scargox")
        w = mc.can_reach(src, 2)
        self.assertTrue(w["reachable"])
        self.assertEqual([h["event_name"] for h in w["witness"]],
                         ["open_outer"])
        self.assertFalse(mc.can_reach(src, 3)["reachable"])


class OrderLifecycle(unittest.TestCase):
    def test_safe_order_proven_with_transition_rule(self):
        r = mc.check_model(read("order_lifecycle.scargox"))
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["states_explored"], 5)
        self.assertEqual(sorted(r["deadlock_states"]),
                         ["cancelled", "delivered"])

    def test_buggy_order_counterexample(self):
        src = read("order_buggy.scargox")
        r = mc.check_model(src)
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "transition rule violated")
        self.assertEqual([h["event_name"] for h in r["counterexample"]],
                         ["pay", "ship", "cancel"])
        proof = mc.verify_counterexample(src, r)
        self.assertTrue(proof["verified"], proof)
        self.assertTrue(proof["transition_broken"])


class ModelErrors(unittest.TestCase):
    def test_missing_annotations(self):
        with self.assertRaises(mc.ModelError):
            mc.check_model("fn step(s, e) { return s }\n"
                           "fn invariant(s) { return true }")

    def test_out_of_domain_return_reported(self):
        src = ("// model: initial=0\n// states: 0=a, 1=b\n"
               "// events: 0=go\n"
               "fn step(s, e) { return 99 }\n"
               "fn invariant(s) { return true }")
        with self.assertRaises(mc.ModelError):
            mc.check_model(src)

    def test_invariant_false_at_initial(self):
        src = ("// model: initial=0\n// states: 0=a\n// events: 0=go\n"
               "fn step(s, e) { return s }\n"
               "fn invariant(s) { return false }")
        r = mc.check_model(src)
        self.assertFalse(r["ok"])
        self.assertEqual(r["counterexample"], [])
        self.assertTrue(mc.verify_counterexample(src, r)["verified"])

    def test_counter_model_scales(self):
        # Counter encoded in finite states 0..50, event 0=inc (capped),
        # 1=reset. Invariant: never exceeds 50. BFS must cover all 51.
        states = ", ".join(f"{i}=n{i}" for i in range(51))
        src = (f"// model: initial=0\n// states: {states}\n"
               "// events: 0=inc, 1=reset\n"
               "fn step(s, e) { if e == 1 { return 0 } "
               "if s < 50 { return s + 1 } return s }\n"
               "fn invariant(s) { return s <= 50 }")
        r = mc.check_model(src)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["states_explored"], 51)
        self.assertEqual(r["transitions_explored"], 102)


if __name__ == "__main__":
    unittest.main(verbosity=2)
