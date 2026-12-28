"""Tests for effects_real.py. Run: python3 test_effects_real.py"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import effects_real as fx

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))  # cargox root


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


class CheckRealSources(unittest.TestCase):
    def test_file_tool_infers_fs(self):
        r = fx.check_file(os.path.join(ROOT, "examples", "file_tool.scargox"))
        main = r["functions"]["main"]
        self.assertIn("Fs", main["inferred_needs"])
        self.assertIn("IoError", main["inferred_fails"])
        self.assertIn("Console", main["inferred_needs"])  # println/write
        # undeclared in the real file -> checker must flag it, not pass it
        self.assertFalse(r["ok"])
        codes = {(e["fn"], e.get("service")) for e in r["errors"]}
        self.assertIn(("main", "Fs"), codes)

    def test_strings_math_infers_random_and_clock(self):
        r = fx.check_file(os.path.join(ROOT, "examples", "strings_math.scargox"))
        needs = r["functions"]["main"]["inferred_needs"]
        self.assertIn("Random", needs)
        self.assertIn("Clock", needs)
        self.assertNotIn("Fs", needs)

    def test_fibonacci_is_pure_except_main_console(self):
        r = fx.check_file(os.path.join(ROOT, "examples", "fibonacci.scargox"))
        self.assertEqual(r["functions"]["fib"]["inferred_needs"], [])
        self.assertEqual(r["functions"]["fib"]["inferred_fails"], [])
        self.assertEqual(r["functions"]["main"]["inferred_needs"], ["Console"])

    def test_demo_declared_passes(self):
        r = fx.check_source(read(HERE, "demo.scargox"), "demo.scargox")
        self.assertTrue(r["ok"], r["errors"])
        self.assertEqual(r["functions"]["greet"]["inferred_needs"],
                         ["Clock", "Console", "Fs"])
        self.assertEqual(r["functions"]["greet"]["inferred_fails"], ["IoError"])


class InferenceRules(unittest.TestCase):
    def test_transitive_and_recursive(self):
        src = """
        fn a(n) { if n <= 0 { return read_file("x") } return a(n - 1) }
        fn b() { return a(3) }
        """
        r = fx.check_source(src)
        self.assertEqual(r["functions"]["b"]["inferred_needs"], ["Fs"])
        self.assertEqual(r["functions"]["b"]["inferred_fails"], ["IoError"])
        self.assertFalse(r["ok"])

    def test_strings_and_comments_do_not_count(self):
        src = '''
        // this comment mentions read_file("x") and https_get("y")
        fn talk() { print("call read_file(x) then run_cmd(y)") }
        '''
        r = fx.check_source(src)
        self.assertEqual(r["functions"]["talk"]["inferred_needs"], ["Console"])

    def test_declared_but_unused_warns(self):
        src = "// needs: Fs, Clock\nfn f() { return time_ms() }"
        r = fx.check_source(src)
        self.assertTrue(r["ok"])
        self.assertEqual([w["code"] for w in r["warnings"]], ["effect_unused"])
        self.assertEqual(r["warnings"][0]["service"], "Fs")

    def test_unknown_call_warns_not_silent(self):
        src = "fn f() { return mystery_lib_fn(1) }"
        r = fx.check_source(src)
        self.assertTrue(r["ok"])
        self.assertEqual(r["functions"]["f"]["unknown_calls"], ["mystery_lib_fn"])

    def test_future_signature_form_accepted_by_checker(self):
        src = "fn f() needs {Fs} fails {IoError} { return read_file(\"x\") }"
        r = fx.check_source(src)
        self.assertTrue(r["ok"], r["errors"])

    def test_toplevel_reported_not_flagged(self):
        src = 'print(read_file("x"))'
        r = fx.check_source(src)
        self.assertTrue(r["ok"])
        self.assertEqual(r["functions"]["<toplevel>"]["inferred_needs"],
                         ["Console", "Fs"])


class ServiceSwapDemo(unittest.TestCase):
    def setUp(self):
        self.src = read(HERE, "demo.scargox")

    def test_memfs_fixed_clock_deterministic_no_disk(self):
        with tempfile.TemporaryDirectory() as root:
            cwd = os.getcwd()
            os.chdir(root)
            try:
                provide = (fx.Provide()
                           .provide("Fs", fx.MemFs({"note.txt": "from-memory"}))
                           .provide("Clock", fx.FixedClock(1234))
                           .provide("Console", fx.CaptureConsole()))
                out = fx.run_with_services(self.src, provide)["output"]
                self.assertEqual(out, ["hello from-memory at 1234"])
                self.assertEqual(os.listdir(root), [])  # zero disk I/O
            finally:
                os.chdir(cwd)

    def test_diskfs_real_clock_same_source(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, "note.txt"), "w") as fh:
                fh.write("from-disk")
            provide = (fx.Provide()
                       .provide("Fs", fx.DiskFs(root))
                       .provide("Clock", fx.RealClock())
                       .provide("Console", fx.CaptureConsole()))
            out = fx.run_with_services(self.src, provide)["output"]
            self.assertEqual(len(out), 1)
            self.assertTrue(out[0].startswith("hello from-disk at "), out)
            stamp = int(out[0].rsplit(" ", 1)[1])
            self.assertGreater(stamp, 1234)  # real epoch ms, not the fake

    def test_missing_service_refused_before_run(self):
        provide = (fx.Provide().provide("Fs", fx.MemFs({"note.txt": "x"}))
                   .provide("Console", fx.CaptureConsole()))  # no Clock
        with self.assertRaises(fx.ScargoxError) as ctx:
            fx.run_with_services(self.src, provide)
        self.assertIn("Clock", str(ctx.exception))

    def test_declared_fails_propagates_as_ioerror(self):
        provide = (fx.Provide().provide("Fs", fx.MemFs({}))  # file missing
                   .provide("Clock", fx.FixedClock(1))
                   .provide("Console", fx.CaptureConsole()))
        with self.assertRaises(fx.ScargoxError) as ctx:
            fx.run_with_services(self.src, provide)
        self.assertEqual(ctx.exception.kind, "IoError")

    def test_undeclared_effects_refused(self):
        src = 'fn f() { return read_file("x") }\nf()'
        provide = (fx.Provide().provide("Fs", fx.MemFs({"x": "1"}))
                   .provide("Console", fx.CaptureConsole()))
        with self.assertRaises(fx.ScargoxError) as ctx:
            fx.run_with_services(src, provide)
        self.assertIn("undeclared", str(ctx.exception))

    def test_diskfs_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as root:
            fs = fx.DiskFs(root)
            with self.assertRaises(fx.ScargoxError):
                fs.builtins()["read_file"]("../secret.txt")


if __name__ == "__main__":
    unittest.main(verbosity=2)
