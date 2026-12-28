#!/usr/bin/env python3
"""Tests for the concise-syntax sugar prototype. Stdlib only.

Run: python3 -m unittest test_sugar -v   (from this folder)
These prove the textual mapping to existing Scargox syntax only;
they do NOT compile the output (that needs ./scargox check/run).
"""
import unittest

from sugar import SugarError, transpile


def one(src):
    return transpile(src).strip()


class TestSugar(unittest.TestCase):
    def test_print_shorthand(self):
        self.assertEqual(one('p "hi", 42'), 'print("hi", 42)')
        self.assertEqual(one("p"), 'print("")')

    def test_one_line_fn(self):
        self.assertEqual(one("sq(n) = n * n"),
                         "fn sq(n) { return n * n }")

    def test_call_is_not_fn_definition(self):
        self.assertEqual(one("print(sq(3))"), "print(sq(3))")

    def test_guard(self):
        self.assertEqual(one("guard x > 0 else return 0"),
                         "if !(x > 0) { return 0 }")
        self.assertEqual(one("guard ready else break"),
                         "if !(ready) { break }")

    def test_return_if(self):
        self.assertEqual(one("return 1 if x < 2"),
                         "if x < 2 { return 1 }")

    def test_increment(self):
        self.assertEqual(one("count++"), "count += 1")
        self.assertEqual(one("lives--"), "lives -= 1")
        self.assertEqual(one("p.x++"), "p.x += 1")

    def test_for_shorthands(self):
        self.assertEqual(one("for i < 10 {"), "for i in 0..10 {")
        self.assertEqual(one("each s in scores {"), "for s in scores {")

    def test_use_imports(self):
        self.assertEqual(one("use math, strings"),
                         'import "math"\nimport "strings"')

    def test_record_shorthand(self):
        self.assertEqual(one("record Point(x, y)"),
                         "record Point { x, y }")

    def test_dict_literal(self):
        self.assertEqual(
            one('d = {score: 95, name: "Vihan"}'),
            'd = dict()\nset_key(d, "score", 95)\nset_key(d, "name", "Vihan")')

    def test_tuple_swap(self):
        out = one("a, b = b, a")
        self.assertEqual(out, "__sgx1_0 = b\n__sgx1_1 = a\na = __sgx1_0\nb = __sgx1_1")

    def test_tuple_arity_error(self):
        with self.assertRaises(SugarError):
            transpile("a, b = 1\n")

    def test_assert(self):
        self.assertEqual(one('assert x > 0, "x must be positive"'),
                         'if !(x > 0) { print("x must be positive"); exit(1) }')

    def test_ternary(self):
        self.assertEqual(
            one('label = score >= 50 ? "pass" : "fail"'),
            'if score >= 50 { label = "pass" } else { label = "fail" }')

    def test_ternary_missing_colon_errors(self):
        with self.assertRaises(SugarError):
            transpile("x = a ? b\n")

    def test_interpolation(self):
        self.assertEqual(one('p "Score {score} for {name}!"'),
                         'print("Score " + (score) + " for " + (name) + "!")')

    def test_interpolation_escaped_braces_and_plain_string(self):
        self.assertEqual(one('p "{{ok}}"'), 'print("{" + "ok" + "}")')
        self.assertEqual(one('p "plain"'), 'print("plain")')

    def test_pipeline(self):
        self.assertEqual(one("clean = name |> trim |> upper"),
                         "clean = upper(trim(name))")
        self.assertEqual(one('x = s |> replace("a", "b")'),
                         'x = replace(s, "a", "b")')
        self.assertEqual(one("name |> trim |> p"), "print(trim(name))")

    def test_methods(self):
        self.assertEqual(one("x = s.trim().upper()"), "x = upper(trim(s))")
        self.assertEqual(one('ok = s.contains("hi")'),
                         'ok = str_contains(s, "hi")')
        self.assertEqual(one("n = scores.len()"), "n = len(scores)")

    def test_unknown_method_untouched(self):
        # record field access / unknown methods must pass through
        self.assertEqual(one("p.x = p.x + 1"), "p.x = p.x + 1")

    def test_when_values_and_default(self):
        src = ('when grade {\n'
               '    "A" => p "Excellent"\n'
               '    "B" | "C" => p "Good"\n'
               '    _ => p "Try again"\n'
               '}\n')
        self.assertEqual(one(src),
                         'if grade == "A" { print("Excellent")\n'
                         '} elif grade == "B" || grade == "C" { print("Good")\n'
                         '} else { print("Try again") }')

    def test_when_ranges(self):
        src = ("when score {\n"
               "    90..=100 => p \"A\"\n"
               "    50..90 => p \"pass\"\n"
               "    _ => p \"fail\"\n"
               "}\n")
        out = one(src)
        self.assertIn("if (score >= 90 && score <= 100)", out)
        self.assertIn("} elif (score >= 50 && score < 90)", out)
        self.assertIn('} else { print("fail") }', out)

    def test_when_without_default_closes_brace(self):
        src = "when x {\n    1 => p \"one\"\n}\n"
        self.assertEqual(one(src), 'if x == 1 { print("one") }')

    def test_when_errors(self):
        with self.assertRaises(SugarError):  # unterminated
            transpile('when x {\n    1 => p "one"\n')
        with self.assertRaises(SugarError):  # _ not last
            transpile('when x {\n    _ => p "a"\n    1 => p "b"\n}\n')
        with self.assertRaises(SugarError):  # missing =>
            transpile('when x {\n    p "a"\n}\n')

    def test_existing_scargox_passes_through(self):
        src = ('fn add(a, b) { return a + b }\n'
                'scores = [85, 92, 78]\n'
                'for s in scores { print(s) }\n'
                'if x > 90 { print("A") } else { print("B") }\n')
        self.assertEqual(transpile(src), src)

    def test_comments_and_strings_not_transformed(self):
        self.assertEqual(one('p "a |> b"  // p not sugar here'),
                         'print("a |> b")  // p not sugar here')
        self.assertEqual(one("// when x {"), "// when x {")

    def test_indentation_preserved(self):
        self.assertEqual(transpile("    count++\n"), "    count += 1\n")

    def test_idempotent_on_own_output(self):
        src = ('use math\n'
               'sq(n) = n * n\n'
               'd = {score: 95}\n'
               'p "sq {sq(3)}"\n'
               'when grade {\n    "A" => p "Excellent"\n    _ => p "ok"\n}\n')
        once = transpile(src)
        self.assertEqual(transpile(once), once)

    def test_line_comments(self):
        out = transpile('p "hi"\nx = 1\n', line_comments=True)
        self.assertIn("// sgx:1", out)
        self.assertNotIn("// sgx:2", out)


if __name__ == "__main__":
    unittest.main()


class TestPlainEnglishUnbroken(unittest.TestCase):
    """Existing plain-English syntax must pass through byte-identical.
    Snippets are the documented forms from LEARN-IN-1-DAY.md / AGENTS.md."""

    def assert_unchanged(self, src):
        self.assertEqual(transpile(src), src)

    def test_lesson10_english_program(self):
        self.assert_unchanged(
            'set name to "Vihan"\n'
            'set score to 95\n'
            'print "Score is" and score\n'
            'if score is greater than 90 then\n'
            '    print "Excellent" and name\n'
            'otherwise\n'
            '    print "Keep trying" and name\n'
            'end\n'
            'for each number from 1 to 5\n'
            '    print number\n'
            'end\n')

    def test_english_website_and_theme(self):
        self.assert_unchanged(
            'use the modern dark theme\n'
            'make a page at home with heading "Hello" and text "Welcome"\n'
            'add a hero to home with heading "Hello" and text "Welcome" and button "Learn" to learn\n'
            'start website on port 8080\n')

    def test_english_library_and_game(self):
        self.assert_unchanged(
            'use the math library\n'
            'make a game called "Coin World"\n'
            'add 24 trees\n'
            'add 12 coins\n'
            'start the game\n')

    def test_english_functions_loops_lists(self):
        self.assert_unchanged(
            'define double with number\n'
            '    return number times 2\n'
            'end\n'
            'set answer to double with 21\n'
            'repeat 3 times\n'
            '    print "Scargox"\n'
            'end\n'
            'set total to 0\n'
            'for each number from 1 to 10\n'
            '    add number to total\n'
            'end\n'
            'print total\n'
            'set weights to fill32 with size 1000000 and value 0.5\n'
            'print sum of weights\n')

    def test_website_placeholders_untouched(self):
        self.assert_unchanged(
            'page("/hello", "<h1>Hello, {name|friend}!</h1>")\n'
            'page("/", "<p>Visits: {visits}</p>")\n')

    def test_compact_existing_untouched(self):
        self.assert_unchanged(
            'website("Scargox", "Code without limits")\n'
            'start(8080)\n'
            'x=95\n'
            'if x>90 { print("A") } elif x>50 { print("B") } else { print("C") }\n'
            'for i in 1 to 10 { print(i) }\n'
            'repeat 3 times { print("again") }\n')
