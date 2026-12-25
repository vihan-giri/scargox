# Scargox libraries

Zero-install standard libraries. Import in one line:

```rust
import "math"
print(clamp(150, 0, 100))
```

Or plain English: `use the math library`.

| Library | Functions | What |
|---|---|---|
| ai | 5 | make_llm, teach, ask_llm... |
| audio | 7 | note_frequency, save_tone, save_melody (WAV)... |
| bits | 8 | bit_get/set/clear/toggle, bit_count, powers of two... |
| color | 12 | rgb_to_hex, hex_to_rgb, hsl_to_hex, mix_hex... |
| config | 8 | key=value settings, [sections], config_set... |
| crypto | 7 | sha256, base64_encode/decode, hex, make_uuid... |
| csv | 5 | csv_field, csv_count, csv_number... |
| data | 18 | stack, queue, set, priority queue... |
| dates | 10 | weekday_name, add_days, days_between... |
| encoding | 11 | Caesar/ROT13, Morse, binary, Roman numerals... |
| files | 5 | read_text, write_text, file_words... |
| finance | 8 | interest, EMI, SIP, break-even, rule of 72... |
| gamekit | 8 | health_bar, level_from_xp, rank_name... |
| geo | 8 | distance_km, bearing_degrees, sin_degrees... |
| graph | 10 | places/edges, BFS distance, connected check... |
| hash | 6 | FNV-1a, djb2, CRC32, Adler-32, buckets... |
| http | 4 | fetch (HTTPS), fetch_json_num... |
| i18n | 7 | number words, Hindi digits, ordinals, time ago... |
| image | 7 | solid/gradient/checker PPM, grayscale, invert... |
| json | 5 | json_number, json_get, json_object... |
| markdown | 9 | md_heading/list/link, markdown_to_html subset... |
| math | 10 | clamp, lerp, gcd, factorial, percent, distance... |
| money | 6 | indian_format, rupees, compact_indian, gst_price... |
| paths | 7 | path_name, folder, extension, join as text... |
| patterns | 9 | match_pattern (* ? [a-z]), find/replace/count... |
| random | 5 | dice, coin_flip, chance... |
| retry | 7 | exponential backoff, should_retry, rate limiter... |
| search | 9 | binary/linear search, merge, kth smallest... |
| semver | 10 | version_compare, bump major/minor/patch... |
| shapes | 9 | circle/triangle/polygon area, point tests... |
| stats | 10 | numbers_from_text, average, median, sort_numbers... |
| strings | 11 | shout, reverse_text, pad_left, title_each_word... |
| testing | 3 | expect_eq, expect_true, expect_text |
| text | 9 | slugify, truncate_text, initials, camel/snake case, plural |
| time | 5 | now_ms, elapsed_ms, format_seconds... |
| units | 9 | km/miles, temperature, weight, bytes, duration |
| urls | 7 | url_encode/decode, query_value, escape_html... |
| validation | 8 | is_email, is_indian_phone, is_url, PIN, password |
| web | 5 | site, launch, add_feature... |
| words | 8 | palindrome, anagram, edit distance, word counts... |

40 libraries, 315 functions. Examples: `libraries/examples/`
(one per library). Tests: `tests/libraries_test.py`.
`./scargox libs` lists them. `./scargox add math` copies one into
your project's `scargox_packages/` and records it in `scargox.toml`;
`./scargox add <folder>` and `./scargox add <git-url>` install local
and git packages the same way.

Honest limits: patterns is a simple pattern language (`*`, `?`,
`[a-z]`, `[!0-9]`, `\` escape), not full regex. stats/data lists
hold whole numbers. image reads/writes PPM (P3) text pictures.
audio writes WAV at 22050 Hz. sha256 is real SHA-256 (checked
against test vectors) but is not a password hash. config is
INI/TOML-lite (key=value, [sections], no arrays/nesting).
markdown_to_html covers headings/bold/italic/code/links/lists
only. semver is numeric major.minor.patch (no pre-release
tags). search/graph/stats lists hold whole numbers; sorting
is insertion sort for small lists. hash/encoding are
fingerprints and puzzles, not security.

Honest count: Rust has ~150k crates, Python ~500k packages. Scargox
does not match that count. The win is that these are built in,
tested, and need zero install.
