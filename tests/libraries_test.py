#!/usr/bin/env python3
"""Scargox library tests: every library in libraries/*.scargox.

Runs real Scargox programs through ./scargox and checks exact output,
including edge cases (invalid input must give a friendly empty/0/false
answer, never a crash). SHA-256 is checked against hashlib, dates
against datetime, geo against a Python haversine, WAV files with the
wave module. Also: every library has an example, every example runs,
all libraries import together, and ./scargox libs counts honestly.
"""
import datetime
import glob
import hashlib
import math
import os
import subprocess
import sys
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCARGOX = os.path.join(ROOT, "scargox")

passed = 0
failed = 0


def report(label, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print(f"PASS {label}")
    else:
        failed += 1
        print(f"FAIL {label} {detail}")


def run_src(src, cwd):
    path = os.path.join(cwd, "prog.scargox")
    with open(path, "w") as f:
        f.write(src)
    r = subprocess.run([SCARGOX, "run", path], cwd=cwd,
                       capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout, r.stderr


def check(label, src, expected, cwd):
    rc, out, err = run_src(src, cwd)
    report(label, rc == 0 and out == expected,
           f"rc={rc} out={out!r} want={expected!r} err={err[:200]}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        # ---- dates (checked against datetime below too) ----
        check("dates", """
import "dates"
print(weekday_name(2026, 12, 21), date_text(2026, 12, 21))
print(add_days("2026-12-21", 10), add_days("2024-02-28", 1))
print(add_days("2026-01-01", 0 - 1), days_between("2026-12-21", "2027-01-01"))
print(is_leap_year(2000), is_leap_year(1900), days_in_month(2024, 2))
print(valid_date(2026, 2, 29), valid_date(2024, 2, 29))
print("[" + add_days("2026-13-01", 1) + "]", "[" + weekday_name(2026, 2, 30) + "]")
print(days_between("junk", "2027-01-01"), date_days(1970, 1, 1), weekday_name(1970, 1, 1))
""", "Monday 21 Dec 2026\n2026-12-31 2024-02-29\n2025-12-31 11\n"
            "true false 29\nfalse true\n[] []\n0 0 Thursday\n", tmp)

        # dates vs datetime for a spread of dates/offsets
        cases = [(2026, 12, 21, 40), (2024, 2, 28, 1), (1900, 3, 1, -60),
                 (2000, 2, 29, 366), (1970, 1, 1, -1), (2031, 6, 15, 1000)]
        src = 'import "dates"\n'
        want = ""
        for y, m, d, off in cases:
            src += f'print(add_days("{y:04d}-{m:02d}-{d:02d}", {off}), weekday_name({y}, {m}, {d}))\n'
            base = datetime.date(y, m, d)
            want += f"{base + datetime.timedelta(days=off)} {base.strftime('%A')}\n"
        check("dates vs datetime", src, want, tmp)

        check("patterns", """
import "patterns"
print(match_pattern("photo.jpg", "*.jpg"), match_pattern("photo.jpg", "*.png"))
print(match_pattern("abc123", "[a-z]*[0-9]"), match_pattern("5", "[!0-9]"))
print(match_pattern("a*c", "a\\\\*c"), match_pattern("", "*"), match_pattern("", "?"))
print(find_pattern("order 1234 done", "[0-9][0-9][0-9][0-9]"), find_pattern("abc", "z*"))
print(count_pattern("a1 b2 c3", "[a-z][0-9]"), count_pattern("abc", ""))
print(replace_pattern("a1 b2", "[0-9]", "#"), "[" + replace_pattern("abc", "", "x") + "]")
print(is_digits("123"), is_digits(""), is_letters("abc"), is_alphanumeric("a1!"))
""", "true false\ntrue false\ntrue true false\n6 -1\n3 0\na# b# [abc]\ntrue false true false\n", tmp)

        # SHA-256 vs hashlib, including padding boundary lengths
        src = 'import "crypto"\n'
        want = ""
        for n in [0, 3, 55, 56, 64, 119, 120, 1000]:
            src += f's = ""\nfor i in 0..{n} {{ s = s + "a" }}\nprint(sha256(s))\n'
            want += hashlib.sha256(b"a" * n).hexdigest() + "\n"
        src += 'print(sha256("hello world"))\n'
        want += hashlib.sha256(b"hello world").hexdigest() + "\n"
        check("crypto sha256 vs hashlib", src, want, tmp)

        check("crypto encodings", """
import "crypto"
print(base64_encode("hello"), base64_decode("aGVsbG8="))
print(base64_encode("f"), base64_encode("fo"), base64_encode(""))
print("[" + base64_decode("!!") + "]", "[" + base64_decode("abc") + "]")
print(hex_encode("hi"), hex_decode("6869"), "[" + hex_decode("zz") + "]")
seed_random(42)
u = make_uuid()
print(len(u), substr(u, 14, 1), substr(u, 8, 1))
print(hash_number(""), hash_number("hello") == hash_number("hello"))
""", "aGVsbG8= hello\nZg== Zm8= \n[] []\n"
            "6869 hi []\n36 4 -\n2166136261 true\n", tmp)

        check("validation", """
import "validation"
print(is_email("vihan@example.in"), is_email("a@b.co"), is_email("a@b"))
print(is_email("bad@@x.in"), is_email("no-at.example.in"))
print(is_indian_phone("+91 98765 43210"), is_indian_phone("09876543210"))
print(is_indian_phone("1234567890"), is_indian_phone("98765"))
print(is_url("https://example.in/page"), is_url("example.in"), is_url("https://localhost/x"))
print(is_url("https://a..b"), is_url("https://a.b:99999"), is_url("https://a.b:abc"), is_url("https://localhost:8080/x"), is_url("HTTPS://example.com"))
print(is_pin_code("110001"), is_pin_code("012345"), is_pin_code("11001"))
print(password_strength("Abcdef1!xyz9"), password_label("abc"), password_strength(""))
print(is_number_text("-12.5"), is_number_text("."), is_number_text("12a"))
print(is_name_text("Vihan Giri"), is_name_text("Vihan123"))
""", "true true false\nfalse false\ntrue true\nfalse false\n"
            "true false true\nfalse false false true true\ntrue false false\n5 Weak 0\n"
            "true false false\ntrue false\n", tmp)

        check("money", """
import "money"
print(indian_format(12345678), indian_format(100000), indian_format(1000), indian_format(0))
print(rupees(123456.5), rupees(0 - 500), rupees(99.999))
print(compact_indian(150000), compact_indian(23000000), compact_indian(999), compact_indian(1500))
print(gst_price(1000, 18), gst_price(1000, 0), discount_price(1000, 100))
print(split_bill(1000, 3), split_bill(1000, 0))
""", "1,23,45,678 1,00,000 1,000 0\n"
            "₹1,23,456.50 -₹500.00 ₹100.00\n"
            "1.5 lakh 2.3 crore 999 1.5 thousand\n1180 1000 0\n333.33 0\n", tmp)

        check("units", """
import "units"
print(floor(km_to_miles(100) * 1000 + 0.5) / 1000, floor(miles_to_km(62.1371) * 10 + 0.5) / 10)
print(celsius_to_fahrenheit(100), fahrenheit_to_celsius(32))
print(floor(kg_to_pounds(10) * 100 + 0.5) / 100, floor(pounds_to_kg(22.0462) * 10 + 0.5) / 10)
print(bytes_text(500), bytes_text(1536), bytes_text(1048576), bytes_text(0 - 5))
print(duration_text(3903), duration_text(65), duration_text(0))
print(height_text(170), height_text(152))
""", "62.137 100\n212 0\n22.05 10\n500 B 1.5 KB 1 MB 0 B\n"
            "1h 5m 3s 1m 5s 0s\n5 ft 7 in 5 ft 0 in\n", tmp)

        check("text", """
import "text"
print(slugify("Hello World! 2026"), "[" + slugify("  --Hi--  ") + "]")
print(truncate_text("hello world", 8), truncate_text("hi", 8), truncate_text("hello", 2))
print(initials("Vihan Giri"), title_words("hello   WORLD"))
print(camel_case("hello world-x"), snake_case("Hello World-x"))
print(count_sentences("Hi. Bye!"), count_sentences("Wait... what?"), count_sentences(""))
print(reading_minutes("one two three"), reading_minutes(""))
print(pluralize("apple", 1), pluralize("apple", 5), pluralize("city", 3))
print(pluralize("day", 2), pluralize("church", 2))
""", "hello-world-2026 [hi]\nhello... hi he\nVG Hello World\n"
            "helloWorldX hello_world_x\n2 2 0\n1 0\n"
            "1 apple 5 apples 3 cities\n2 days 2 churches\n", tmp)

        check("urls", """
import "urls"
print(url_encode("a b&c"), url_decode("a%20b+c"), url_decode("%zz"))
print(query_value("https://x.in/?name=Vihan+G&x=1", "name"))
print("[" + query_value("https://x.in/", "name") + "]")
print(url_host("https://example.in:8080/p"), url_host("example.in/page"))
print(url_host("https://trusted.com@evil.com/p"), url_host("https://[::1]:8080/p"), url_path("https://x.in?q=/nope"))
print(url_path("https://example.in/about?x=1"), url_path("https://example.in"))
print(escape_html("<b>\\"hi\\"</b>"), strip_tags("<p>Hello <b>world</b></p>"))
print(strip_tags("<p>hi"))
""", "a%20b%26c a b c %zz\nVihan G\n[]\nexample.in example.in\n"
            "evil.com ::1 /\n"
            "/about /\n&lt;b&gt;&quot;hi&quot;&lt;/b&gt; Hello world\nhi\n", tmp)

        check("color", """
import "color"
print(rgb_to_hex(255, 136, 0), rgb_to_hex(300, 0 - 5, 0), hex_to_rgb("#ff8800"))
print(hex_red("#ff8800"), hex_green("#ff8800"), hex_blue("#ff8800"))
print(hex_number("#f80"), hex_number("zz"), "[" + hex_to_rgb("zz") + "]")
print(mix_hex("#000000", "#ffffff", 0.5), "[" + mix_hex("zz", "#ffffff", 0.5) + "]")
print(lighten_hex("#336699", 50), darken_hex("#336699", 50))
print(is_dark_hex("#111111"), is_dark_hex("#eeeeee"), is_dark_hex("zz"))
print(hsl_to_hex(0, 100, 50), hsl_to_hex(120, 100, 25), hsl_to_hex(32, 100, 50))
print(rgb_to_hsl(255, 136, 0), rgb_to_hsl(0, 0, 0))
""", "#ff8800 #ff0000 255,136,0\n255 136 0\n16746496 -1 []\n"
            "#808080 []\n#99b3cc #1a334d\ntrue false false\n"
            "#ff0000 #008000 #ff8800\n32,100,50 0,0,0\n", tmp)

        # geo vs Python haversine/bearing
        lat1, lon1, lat2, lon2 = 28.6139, 77.2090, 19.0760, 72.8777
        p = math.radians
        a = (math.sin(p(lat2 - lat1) / 2) ** 2 + math.cos(p(lat1)) *
             math.cos(p(lat2)) * math.sin(p(lon2 - lon1) / 2) ** 2)
        want_km = 6371 * 2 * math.asin(math.sqrt(a))
        y = math.sin(p(lon2 - lon1)) * math.cos(p(lat2))
        x = (math.cos(p(lat1)) * math.sin(p(lat2)) - math.sin(p(lat1)) *
             math.cos(p(lat2)) * math.cos(p(lon2 - lon1)))
        want_brg = (math.degrees(math.atan2(y, x)) + 360) % 360
        rc, out, err = run_src(f"""
import "geo"
print(distance_km({lat1}, {lon1}, {lat2}, {lon2}))
print(bearing_degrees({lat1}, {lon1}, {lat2}, {lon2}))
print(distance_km(10, 10, 10, 10), distance_km(999, 0, 0, 0))
print(bearing_degrees(0, 0, 10, 0), bearing_degrees(0, 0, 0, 10))
print(floor(sin_degrees(30) * 1000 + 0.5) / 1000, floor(cos_degrees(60) * 1000 + 0.5) / 1000)
print(is_near({lat1}, {lon1}, 28.7, 77.3, 20), travel_minutes(120, 60), travel_minutes(120, 0))
print(midpoint_text(0, 0, 10, 20))
""", tmp)
        lines = out.splitlines()
        ok = (rc == 0 and len(lines) == 7
              and abs(float(lines[0]) - want_km) < 0.01
              and abs(float(lines[1]) - want_brg) < 0.01
              and lines[2:] == ["0 -1", "0 90", "0.5 0.5",
                                 "true 120 0", "5,10"])
        report("geo vs python haversine", ok,
               f"rc={rc} out={out!r} want_km={want_km} err={err[:200]}")

        check("gamekit", """
import "gamekit"
print(health_bar(7, 10, 10), health_bar(0, 10, 5), health_bar(99, 10, 5))
print(level_from_xp(0), level_from_xp(450), xp_for_level(1), xp_for_level(3))
print(rank_name(50), rank_name(750), rank_name(5000))
print(manhattan_distance(0, 0, 3, 4), is_in_range(0, 0, 3, 4, 5), is_in_range(0, 0, 3, 4, 4))
print(wrap_value(0 - 1, 10), wrap_value(12, 10), wrap_value(5, 0))
print(combo_bonus(100, 5), combo_bonus(100, 99))
""", "[#######---] [-----] [#####]\n1 3 0 400\n"
            "Bronze Platinum Grandmaster\n7 true false\n9 2 0\n150 300\n", tmp)

        check("stats", """
import "stats"
marks = numbers_from_text("85, 92, 78, 92")
print(numbers_text(marks), sum_numbers(marks), average(marks))
print(smallest(marks), largest(marks), median(marks), number_range(marks))
print(numbers_text(sort_numbers(numbers_from_text("5,1,4,1"))))
print(std_dev(numbers_from_text("2,4,4,4,5,5,7,9")))
print(numbers_text(numbers_from_text("x -3 y 7")))
empty = numbers_from_text("")
print(average(empty), median(empty), smallest(empty), std_dev(empty))
""", "85, 92, 78, 92 347 86.75\n78 92 88.5 14\n1, 1, 4, 5\n2\n"
            "-3, 7\n0 0 0 0\n", tmp)

        check("data", """
import "data"
s = new_stack()
stack_push(s, 1)
stack_push(s, 2)
stack_push(s, 3)
print(stack_peek(s), stack_pop(s), stack_pop(s), stack_size(s), stack_pop(s), stack_pop(s))
q = new_queue()
queue_push(q, 1)
queue_push(q, 2)
queue_push(q, 3)
print(queue_peek(q), queue_pop(q), queue_pop(q), queue_size(q))
bag = new_set()
print(set_add(bag, "apple"), set_add(bag, "apple"), set_has(bag, "pear"), set_size(bag))
pq = new_priority_queue()
pq_push(pq, 5)
pq_push(pq, 0 - 1)
pq_push(pq, 3)
print(pq_pop_min(pq), pq_pop_min(pq), pq_pop_min(pq), pq_pop_min(pq))
""", "3 3 2 1 1 0\n1 1 2 1\ntrue false false 1\n-1 3 5 0\n", tmp)

        check("image", """
import "image"
pic = solid_ppm(2, 2, 255, 0, 0)
print(ppm_size(pic), ppm_size(gradient_ppm(4, 3)), ppm_size(checker_ppm(8, 8, 2)))
print("[" + ppm_size("hello") + "]", "[" + grayscale_ppm("junk") + "]")
print("[" + solid_ppm(0, 5, 0, 0, 0) + "]")
gray = ppm_pixels(grayscale_ppm(pic))
print(array_get_int(gray, 3), array_get_int(gray, 4))
inv = ppm_pixels(invert_ppm(pic))
print(array_get_int(inv, 3), array_get_int(inv, 4), array_get_int(inv, 5))
print("[" + ppm_size("P3\\n2 2\\n255\\n0 0 0\\n") + "]")
""", "2x2 4x3 8x8\n[] []\n[]\n76 76\n0 255 255\n[]\n", tmp)

        check("audio", """
import "audio"
print(note_frequency("A4"), floor(note_frequency("C4") * 100 + 0.5) / 100)
print(note_frequency("H2"), note_frequency(""), melody_seconds("C4 E4:2 G4"))
print(melody_seconds(""), melody_seconds("R:2"))
print(save_tone("tone.wav", 440, 0.5), save_tone("x.wav", 5, 1))
print(save_melody("song.wav", "C4 E4 G4:2"), save_melody("x.wav", "ZZZ"))
print(save_beep("beep.wav"))
""", "440 261.63\n0 0 1.4\n0 0.7\ntrue false\ntrue false\ntrue\n", tmp)
        for name, seconds in [("tone.wav", 0.5), ("song.wav", 1.4),
                              ("beep.wav", 0.2)]:
            path = os.path.join(tmp, name)
            try:
                with wave.open(path) as w:
                    ok = (w.getnchannels() == 1 and w.getframerate() == 22050
                          and w.getsampwidth() == 2
                          and abs(w.getnframes() / 22050 - seconds) < 0.01)
            except Exception as e:  # noqa: BLE001
                ok, detail = False, str(e)
            else:
                detail = ""
            report(f"audio wav {name}", ok, detail)

        check("search", """
import "search"
import "stats"
marks = numbers_from_text("85, 92, 78, 92")
print(linear_search(marks, 92), linear_search(marks, 50))
print(contains_value(marks, 78), count_value(marks, 92))
sorted_marks = sort_numbers(numbers_from_text("85, 92, 78, 92"))
print(binary_search(sorted_marks, 92), binary_search(sorted_marks, 50))
print(numbers_text(sort_descending(numbers_from_text("3, 1, 4, 1"))))
print(numbers_text(reverse_numbers(numbers_from_text("1, 2, 3"))))
print(numbers_text(unique_numbers(numbers_from_text("5, 1, 5, 2, 1"))))
print(numbers_text(merge_sorted(numbers_from_text("1, 4, 9"),
                                numbers_from_text("2, 3, 10"))))
print(kth_smallest(marks, 1), kth_smallest(marks, 4),
      kth_smallest(marks, 5), kth_smallest(marks, 0))
empty = numbers_from_text("")
print(linear_search(empty, 1), binary_search(empty, 1),
      numbers_text(unique_numbers(empty)))
""", "1 -1\ntrue 2\n2 -1\n4, 3, 1, 1\n3, 2, 1\n5, 1, 2\n1, 2, 3, 4, 9, 10\n"
            "78 92 0 0\n-1 -1 \n", tmp)

        check("graph", """
import "graph"
city = new_graph(5)
print(graph_places(city), graph_add_edge(city, 0, 1),
      graph_add_edge(city, 1, 2), graph_add_edge(city, 2, 3),
      graph_add_edge(city, 9, 1))
print(graph_has_edge(city, 1, 0), graph_has_edge(city, 0, 3))
print(graph_degree(city, 1), "[" + graph_neighbors(city, 1) + "]",
      "[" + graph_neighbors(city, 4) + "]")
print(graph_distance(city, 0, 3), graph_distance(city, 0, 0),
      graph_distance(city, 0, 4), graph_distance(city, 0, 9))
print(graph_connected(city), graph_edge_count(city))
graph_add_edge(city, 3, 4)
print(graph_connected(city), graph_edge_count(city))
oneway = new_graph(2)
graph_add_oneway(oneway, 0, 1)
print(graph_has_edge(oneway, 1, 0), graph_distance(oneway, 1, 0),
      graph_edge_count(oneway), graph_connected(oneway))
print(graph_places(new_graph(0 - 3)), graph_connected(new_graph(1)))
""", "5 true true true false\ntrue false\n2 [0, 2] []\n3 0 -1 -1\n"
            "false 3\ntrue 4\nfalse -1 1 false\n0 true\n", tmp)

        check("encoding", """
import "encoding"
print(caesar_encode("hello", 3), caesar_decode("khoor", 3),
      caesar_encode("xyz", 3), caesar_encode("Hello, World!", 13))
print(rot13(rot13("secret")), caesar_encode("abc", 29),
      caesar_encode("abc", 0 - 1))
print(morse_encode("sos"), morse_encode("hi there"))
print(morse_decode("... --- ..."), morse_decode(".... .. / - .... . .-. ."))
print("[" + morse_encode("") + "]", "[" + morse_decode("... /") + "]")
print(binary_text(13), binary_text(0), binary_text(0 - 5),
      from_binary("1101"), from_binary("-101"), from_binary("junk"))
print(roman_numeral(2026), roman_numeral(4), roman_numeral(3999),
      "[" + roman_numeral(0) + "]", "[" + roman_numeral(4000) + "]")
print(from_roman("MMXXVI"), from_roman("IV"), from_roman("junk"),
      from_roman(""))
""", "khoor hello abc Uryyb, Jbeyq!\nsecret def zab\n... --- ... "
            ".... .. / - .... . .-. .\nsos hi there\n[] [s]\n"
            "1101 0 -101 13 -5 0\nMMXXVI IV MMMCMXCIX [] []\n"
            "2026 4 0 0\n", tmp)

        check("hash", """
import "hash"
print(crc32_hash("123456789"), crc32_hash(""))
print(adler32_hash("Wikipedia"), fnv1a_hash("hello"),
      fnv1a_hash(""), djb2_hash("hello"))
print(hash_hex("hello world"), hash_hex(""))
print(hash_bucket("vihan", 16), hash_bucket("vihan", 0),
      hash_bucket("vihan", 1))
""", "3421780262 0\n300286872 1335831723 2166136261 261238937\n"
            "0d4a1185 00000000\n15 0 0\n", tmp)

        check("semver", """
import "semver"
print(version_valid("1.2.3"), version_valid("v1.2"),
      version_valid("1.2.3-beta"), version_valid("1..2"),
      version_valid(""), version_valid("1.2.3.4"))
print(version_major("1.2.3"), version_minor("1.2.3"),
      version_patch("1.2"), version_part("v2.5.9", 1))
print(version_compare("1.10.0", "1.9.0"),
      version_compare("1.2.3", "1.2.3"),
      version_compare("1.2", "1.2.1"),
      version_newer("2.0.0", "1.9.9"))
print(version_bump_major("1.2.3"), version_bump_minor("1.2.3"),
      version_bump_patch("1.2.3"))
""", "true true false false false false\n1 2 0 5\n1 0 -1 true\n"
            "2.0.0 1.3.0 1.2.4\n", tmp)

        check("config", """
import "config"
settings = "# app\\nname = My App\\nport = 8080\\ndebug = yes\\nempty =\\n[db]\\nhost = localhost\\nport = 5432\\n"
print(config_value(settings, "name"), config_number(settings, "port"))
print(config_flag(settings, "debug"), config_has(settings, "empty"),
      config_has(settings, "missing"))
print(config_section_value(settings, "db", "host"),
      config_section_value(settings, "db", "port"),
      "[" + config_value(settings, "host") + "]")
print(config_keys(settings))
updated = config_set(settings, "port", "9090")
print(config_number(updated, "port"),
      config_section_value(updated, "db", "port"))
added = config_set(settings, "theme", "dark")
print(config_value(added, "theme"),
      config_section_value(added, "db", "host"))
print("[" + config_value("a = \\"quoted\\"\\n", "a") + "]",
      config_number("x = nope\\n", "x"))
""", "My App 8080\ntrue true false\nlocalhost 5432 []\n"
            "name, port, debug, empty\n9090 5432\ndark localhost\n"
            "[quoted] 0\n", tmp)

        check("retry", """
import "retry"
print(backoff_ms(1, 100, 1000), backoff_ms(2, 100, 1000),
      backoff_ms(3, 100, 1000), backoff_ms(9, 100, 1000),
      backoff_ms(0, 100, 1000))
print(backoff_total_ms(3, 100, 1000), backoff_total_ms(0, 100, 1000))
print(should_retry(429), should_retry(503), should_retry(404),
      should_retry(200))
print(retry_after_ms("5"), retry_after_ms("soon"),
      retry_after_ms(""))
limiter = new_rate_limiter(2, 60000)
print(rate_allow(limiter, 1000), rate_allow(limiter, 2000),
      rate_allow(limiter, 3000), rate_remaining(limiter, 3000))
print(rate_allow(limiter, 61000), rate_remaining(limiter, 61000),
      rate_remaining(limiter, 999999))
""", "100 200 400 1000 100\n700 0\ntrue true false false\n"
            "5000 -1 -1\ntrue true false 0\ntrue 1 2\n", tmp)

        check("markdown", """
import "markdown"
print(md_heading("Title", 2), md_heading("Title", 9))
print(md_bold("b"), md_italic("i"), md_code("x=1"),
      md_link("site", "https://example.com"))
print(md_list("apples; bananas; milk"))
print(md_escape("a *b* [c]"))
print(markdown_to_html("# Hi\\n\\nHello **world** and *you*\\n\\n- one\\n- two\\n"))
print(markdown_to_html("a `code` [link](https://x.y) <tag>\\n"))
""", "## Title ###### Title\n**b** *i* `x=1` "
            "[site](https://example.com)\n- apples\n- bananas\n"
            "- milk\na \\*b\\* \\[c\\]\n<h1>Hi</h1>\n"
            "<p>Hello <strong>world</strong> and <em>you</em></p>\n"
            "<ul>\n<li>one</li>\n<li>two</li>\n</ul>\n\n"
            "<p>a <code>code</code> "
            "<a href=\"https://x.y\">link</a> &lt;tag&gt;</p>\n\n",
            tmp)

        check("i18n", """
import "i18n"
print(number_words(0), number_words(42), number_words(115))
print(number_words(1234), number_words(1000000),
      number_words(0 - 7))
print(ordinal_text(1), ordinal_text(2), ordinal_text(3),
      ordinal_text(11), ordinal_text(23))
print(western_format(1234567), western_format(0 - 1234),
      western_format(999))
print(hindi_digits("2026"), english_digits(hindi_digits("2026")))
print(time_ago_text(2), time_ago_text(45), time_ago_text(60),
      time_ago_text(3600), time_ago_text(86400),
      time_ago_text(31536000))
""", "zero forty-two one hundred fifteen\n"
            "one thousand two hundred thirty-four one million "
            "minus seven\n1st 2nd 3rd 11th 23rd\n1,234,567 -1,234 999\n"
            "२०२६ 2026\njust now 45 seconds ago 1 minute ago "
            "1 hour ago 1 day ago 1 year ago\n", tmp)

        check("shapes", """
import "shapes"
print(floor(circle_area(7) * 100 + 0.5) / 100,
      floor(circle_circumference(7) * 100 + 0.5) / 100)
print(rectangle_area(3, 4), rectangle_perimeter(3, 4),
      triangle_area(10, 4))
print(triangle_area_sides(3, 4, 5), triangle_area_sides(1, 2, 10))
print(polygon_area("0,0;10,0;10,10;0,10"),
      polygon_area("0,0;4,0;0,3"), polygon_area("0,0;1,1"))
print(point_in_circle(3, 4, 0, 0, 5),
      point_in_circle(6, 0, 0, 0, 5),
      point_in_rectangle(5, 5, 0, 0, 10, 10),
      point_in_rectangle(11, 5, 0, 0, 10, 10))
""", "153.94 43.98\n12 14 20\n6 0\n100 6 0\ntrue false true false\n",
            tmp)

        check("finance", """
import "finance"
print(simple_interest(10000, 10, 2), compound_amount(10000, 10, 2))
print(floor(emi_amount(100000, 12, 12) * 100 + 0.5) / 100,
      emi_amount(12000, 0, 12), emi_amount(1000, 10, 0))
print(floor(sip_future_value(1000, 12, 12) * 100 + 0.5) / 100,
      sip_future_value(1000, 0, 12))
print(roi_percent(500, 2000), roi_percent(5, 0),
      profit_margin_percent(1000, 750))
print(break_even_units(10000, 500, 300),
      break_even_units(10001, 500, 300),
      break_even_units(100, 200, 300))
print(rule72_years(12), rule72_years(0))
""", "2000 12100\n8884.88 1000 0\n12809.33 12000\n25 0 25\n"
            "50 51 -1\n6 0\n", tmp)

        check("words", """
import "words"
print(is_palindrome("Race car"), is_palindrome("hello"),
      is_palindrome(""))
print(is_anagram("listen", "silent"), is_anagram("hello", "world"),
      is_anagram("", ""))
print(edit_distance("kitten", "sitting"),
      edit_distance("abc", "abc"), edit_distance("", "abc"),
      edit_distance("abc", ""))
print("[" + common_prefix("flower", "flow") + "]",
      "[" + common_prefix("dog", "cat") + "]")
print(hamming_distance("karolin", "kathrin"),
      hamming_distance("abc", "abcd"))
print(word_count_of("the cat, the dog", "the"),
      word_count_of("other", "the"))
print(most_common_word("the cat and the dog"),
      "[" + most_common_word("") + "]")
print("[" + letters_only("Hi, There!") + "]")
""", "true false false\ntrue false false\n3 0 3 3\n[flow] []\n"
            "3 -1\n2 0\nthe []\n[hithere]\n", tmp)

        check("bits", """
import "bits"
print(bit_get(13, 0), bit_get(13, 1), bit_get(13, 99))
print(bit_set(8, 0), bit_clear(9, 3), bit_toggle(9, 3),
      bit_toggle(9, 1))
print(bit_count(13), bit_count(0), bit_count(0 - 1))
print(is_power_of_two(16), is_power_of_two(15),
      is_power_of_two(0))
print(next_power_of_two(100), next_power_of_two(16),
      next_power_of_two(1), next_power_of_two(0))
print(bit_mask(4), bit_mask(0), bit_mask(1))
""", "1 0 0\n9 1 1 11\n3 0 64\ntrue false false\n128 16 1 1\n"
            "15 0 1\n", tmp)

        check("paths", """
import "paths"
print(path_name("a/b/report.txt"), path_name("a/b/"),
      path_name("report.txt"))
print("[" + path_folder("a/b/report.txt") + "]",
      "[" + path_folder("report.txt") + "]",
      path_folder("/report.txt"))
print(path_extension("report.txt"),
      path_extension("archive.tar.gz"),
      "[" + path_extension("README") + "]",
      "[" + path_extension(".hidden") + "]")
print(path_without_extension("a/report.txt"),
      path_without_extension("a/README"))
print(path_join_text("a/b", "c.txt"),
      path_join_text("a/b/", "c.txt"),
      path_join_text("a/b", "/etc/passwd"),
      path_join_text("", "c.txt"))
print(path_is_absolute("/etc"), path_is_absolute("etc"),
      path_last_slash("a/b/c"), path_last_slash("abc"))
""", "report.txt b report.txt\n[a/b] [] /\ntxt gz [] []\n"
            "a/report a/README\na/b/c.txt a/b/c.txt /etc/passwd "
            "c.txt\ntrue false 3 -1\n", tmp)

        # every library has an example, and every example runs
        libs = sorted(glob.glob(os.path.join(ROOT, "libraries", "*.scargox")))
        for lib in libs:
            name = os.path.splitext(os.path.basename(lib))[0]
            example = os.path.join(ROOT, "libraries", "examples",
                                   name + ".scargox")
            report(f"example exists {name}", os.path.exists(example))
            # web example starts a server, http example needs network:
            # check they exist, do not run them here
            if os.path.exists(example) and name not in ("web", "http"):
                r = subprocess.run([SCARGOX, "run", example], cwd=tmp,
                                   capture_output=True, text=True,
                                   timeout=120)
                report(f"example runs {name}",
                       r.returncode == 0 and len(r.stdout) > 0,
                       f"rc={r.returncode} err={r.stderr[:200]}")

        check("strings title_each_word", """
import "strings"
print(title_each_word("hello WORLD from scargox"))
print(title_each_word("vihan-labs  plain   english"))
print("[" + title_each_word("") + "]", title_each_word("don't stop"))
""", "Hello World From Scargox\nVihan-Labs  Plain   English\n"
            "[] Don't Stop\n", tmp)

        check("strings nth_word", """
import "strings"
print(nth_word("one two three", 0), nth_word("one  two\tthree", 2))
print("[" + nth_word("one two", 5) + "]", "[" + nth_word("one two", 0 - 1) + "]", "[" + nth_word("", 0) + "]")
print("[" + nth_word("  lead trail  ", 1) + "]")
""", "one three\n[] [] []\n[trail]\n", tmp)

        check("strings last_word", """
import "strings"
print(last_word("one two three"), last_word("one\ttwo"))
print("[" + last_word("  lead trail  ") + "]", "[" + last_word("") + "]", "[" + last_word("   ") + "]")
print(last_word("single"))
""", "three two\n[trail] [] []\nsingle\n", tmp)

        check("strings first_word", """
import "strings"
print(first_word("one two three"), first_word("one\ttwo"))
print("[" + first_word("  lead trail  ") + "]", "[" + first_word("") + "]", "[" + first_word("   ") + "]")
print(first_word("single"))
""", "one one\n[lead] [] []\nsingle\n", tmp)

        # all libraries import together and work together
        src = "".join(
            f'import "{os.path.splitext(os.path.basename(p))[0]}"\n'
            for p in libs)
        src += ('print(clamp(150, 0, 100), slugify("Hi There"), '
                'indian_format(100000), weekday_name(2026, 12, 21))\n')
        check("all libraries together", src,
              "100 hi-there 1,00,000 Monday\n", tmp)

        # ./scargox libs counts honestly (same method as the listing:
        # one per line starting with "fn ")
        total = 0
        for lib in libs:
            text = open(lib).read()
            total += text.count("\nfn ") + (1 if text.startswith("fn ") else 0)
        r = subprocess.run([SCARGOX, "libs"], cwd=ROOT,
                           capture_output=True, text=True, timeout=60)
        listed = sum(1 for line in r.stdout.splitlines()
                     if line.startswith('  import "'))
        report("libs listing count",
               r.returncode == 0
               and f"Total: {total} library functions" in r.stdout
               and listed == len(libs),
               f"rc={r.returncode} total={total} listed={listed} "
               f"libs={len(libs)} out={r.stdout[-200:]}")

    print(f"\n{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
