"""Tests for property_real.py. Run: python3 test_property_real.py"""
import os
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import property_real as pr

HERE = os.path.dirname(os.path.abspath(__file__))


class ScargoxProperty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns, cls.source = pr.load_scargox(
            os.path.join(HERE, "property_demo.scargox"))

    def test_compiled_scargox_function_values(self):
        # integer division semantics of the Scargox source, not Python /
        self.assertEqual(self.ns["page_count"](0), 0)
        self.assertEqual(self.ns["page_count"](1), 1)
        self.assertEqual(self.ns["page_count"](25), 1)
        self.assertEqual(self.ns["page_count"](26), 2)
        self.assertEqual(self.ns["page_count_buggy"](26), 1)

    def test_bug_found_shrunk_to_one_and_replays(self):
        r = pr.check(self.ns["prop_pages_fit_buggy"], pr.ints(0, 1000),
                     trials=200, seed=0, name="buggy", source=self.source)
        self.assertFalse(r["ok"])
        self.assertEqual(r["shrunk"], 1)
        rep = pr.replay(r["replay"], self.ns["prop_pages_fit_buggy"],
                        source=self.source)
        self.assertTrue(rep["replayed"])
        self.assertFalse(rep["ok"])
        self.assertEqual(rep["verdict"], "failure reproduced")
        self.assertEqual(rep["value"], 1)

    def test_replay_refuses_changed_source(self):
        r = pr.check(self.ns["prop_pages_fit_buggy"], pr.ints(0, 1000),
                     trials=200, seed=0, source=self.source)
        rep = pr.replay(r["replay"], self.ns["prop_pages_fit_buggy"],
                        source=self.source + "\n// edited\n")
        self.assertFalse(rep["replayed"])
        self.assertIn("source changed", rep["reason"])

    def test_fixed_clamp_reverse_pass(self):
        self.assertTrue(pr.check(self.ns["prop_pages_fit"],
                                 pr.ints(0, 100000), trials=500, seed=0)["ok"])
        self.assertTrue(pr.check(
            self.ns["prop_clamp_in_range"],
            pr.tuples(pr.ints(-50, 50), pr.ints(-20, 20), pr.ints(-20, 20)),
            trials=500, seed=1)["ok"])
        self.assertTrue(pr.check(self.ns["prop_reverse_twice"],
                                 pr.text(max_len=16), trials=300, seed=2)["ok"])

    def test_deterministic_seed(self):
        a = pr.check(self.ns["prop_pages_fit_buggy"], pr.ints(0, 1000),
                     trials=200, seed=42)
        b = pr.check(self.ns["prop_pages_fit_buggy"], pr.ints(0, 1000),
                     trials=200, seed=42)
        self.assertEqual(a["found"], b["found"])
        self.assertEqual(a["trial"], b["trial"])


class Shrinking(unittest.TestCase):
    def test_int_shrink_locally_minimal(self):
        minimal, _ = pr.shrink(535, lambda n: n >= 100)
        self.assertEqual(minimal, 100)
        # every candidate of the minimum must pass (not fail)
        self.assertTrue(all(not (c >= 100) for c in
                            pr.shrink_candidates(minimal)))

    def test_negative_int_shrink(self):
        minimal, _ = pr.shrink(-535, lambda n: n <= -100)
        self.assertEqual(minimal, -100)

    def test_list_shrink(self):
        minimal, _ = pr.shrink([9, 8, 7, 6, 5], lambda xs: sum(xs) > 10)
        self.assertTrue(sum(minimal) > 10)
        for cand in pr.shrink_candidates(minimal):
            self.assertFalse(sum(cand) > 10, f"{cand} still fails")

    def test_text_shrink(self):
        minimal, _ = pr.shrink("xxneedlexx", lambda s: "needle" in s)
        self.assertEqual(minimal, "needle")

    def test_tuple_shrink_and_replay(self):
        prop = lambda a, b: a + b < 10
        r = pr.check(prop, pr.tuples(pr.ints(0, 100), pr.ints(0, 100)),
                     trials=100, seed=3)
        self.assertFalse(r["ok"])
        self.assertEqual(sum(r["shrunk"]), 10)
        rep = pr.replay(r["replay"], prop)
        self.assertFalse(rep["ok"])
        self.assertEqual(tuple(rep["value"]), r["shrunk"])

    def test_crash_is_failure_and_shrinks(self):
        def prop(n):
            if n >= 5:
                raise ValueError("boom")
            return True
        r = pr.check(prop, pr.ints(0, 100), trials=100, seed=0)
        self.assertFalse(r["ok"])
        self.assertEqual(r["shrunk"], 5)


class ExecutableAdapter(unittest.TestCase):
    def test_stand_in_executable(self):
        # Stand-in for a natively built Scargox binary (harness_arg.scargox
        # shape): argv[1]=rows, stdout=page count. Native binary itself
        # was not built/run in this change; adapter logic is what is proven.
        with tempfile.TemporaryDirectory() as root:
            exe = os.path.join(root, "page_count")
            with open(exe, "w") as fh:
                fh.write("#!/usr/bin/env python3\n"
                         "import sys\n"
                         "rows = int(sys.argv[1])\n"
                         "print((rows + 24) // 25)\n")
            os.chmod(exe, os.stat(exe).st_mode | stat.S_IEXEC)
            r = pr.check_executable(
                [exe],
                lambda rows, out, rc: rc == 0 and int(out) * 25 >= rows,
                pr.ints(0, 1000), trials=50, seed=0)
            self.assertTrue(r["ok"], r)


if __name__ == "__main__":
    unittest.main(verbosity=2)
