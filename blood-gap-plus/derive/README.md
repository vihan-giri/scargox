# derive — @derive generating real Scargox from record definitions

`scargox_derive.py` reads `record` definitions in real Scargox source
and generates Scargox code the real compiler compiles and runs:

```scargox
// @derive(User, json, eq, show, cli, sql, http)
record User { name: str, score, ratio: f64, active: bool }
```

generates `user_to_json`/`user_from_json` (string-escaped),
`user_eq`, `user_show`, `user_from_args` (`--name Ada --score 42`),
`user_create_table_sql`/`user_insert_sql` (quote-escaped), and
`user_register_routes(sample)` (`/api/users` + `/api/users/schema`).
No annotation = derive everything for every record. Field types:
str, bool, f64/f32, i64/i32, untyped (numeric); anything else errors.

```sh
python3 scargox_derive.py run example.scargox -- --name Ada --score 42 --ratio 2.5 --active true
python3 scargox_derive.py show example.scargox
python3 test_derive.py   # proof suite
```

Proof highlights: JSON round-trip with quotes/backslash in the name
parses back equal (`user_eq` true); CLI args build the record; the
generated SQL executes against real SQLite and the row reads back;
generated HTTP routes answer real GETs with the sample JSON and schema;
a second record shape (Product) and selective derives work; unknown
type/kind/record are rejected, not guessed.

Honest limits: external code generation, not compiler-integrated
@derive — you run this tool and compile its output. JSON is flat
objects via the json_str/json_num builtins (no nested records);
missing fields yield empty/0. Table name is lower(name)+"s". The HTTP
route serves a fixed sample record (api() registers a fixed body),
not a live store. `derive.py` is the earlier Python-output demo, kept
untouched.
