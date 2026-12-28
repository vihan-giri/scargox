# Scargox tooling-plus — LSP, debugger helper, local package manager

Additions-only developer tooling (Python 3 standard library, fully
offline, no network/HTTPS). Nothing here modifies the compiler or
existing files.

## 1. LSP server — `scargox_lsp.py`

Minimal Language Server over stdio (Content-Length JSON-RPC), usable
from any LSP client (VS Code generic LSP, Neovim, Emacs, …):

- `initialize` / `shutdown` / `exit`, full document sync
  (`didOpen` / `didChange` / `didClose`)
- **Diagnostics** on open/change: unmatched/unclosed delimiters,
  unterminated string, duplicate `fn`, unknown `import "lib"`.
  Deliberately conservative — full checking stays `./scargox check --json`.
- **Completion**: keywords, documented builtins, functions defined in
  the open file, and every function found in `../libraries/*.scargox`.
- **Hover**: builtin docs, keyword docs, library signature + which
  library to import, user-function definition line.
- **Go-to-definition** for functions in the same file, and
  **document symbols** (`fn` / `record`).

Run: `python3 tooling-plus/scargox_lsp.py` (an editor launches it;
it speaks only LSP on stdio).

## 2. Debugger helper — `scargox_debug.py`

Probe/trace debugging with the real compiler. It writes an
instrumented **copy** to a temp folder (your file is never touched),
inserts `print("[break] line N")` probes before chosen lines plus
optional `--watch var` value prints, runs it via `../scargox run`,
and reports hits, not-hit lines, output, exit code and time.

```sh
python3 tooling-plus/scargox_debug.py check  tooling-plus/samples/demo.scargox
python3 tooling-plus/scargox_debug.py run    tooling-plus/samples/demo.scargox --break 5,7 --watch total
python3 tooling-plus/scargox_debug.py trace  tooling-plus/samples/demo.scargox --json
```

Honest limit: this is not an interactive step debugger. Scargox
native binaries carry no debug-info format yet, so gdb/lldb cannot
step at source level; probes are the working route today. A
`--watch` variable must be in scope at the breakpoint line.

## 3. Local package manager — `scargox_pkg.py`

Offline registry over the project's own `libraries/` folder. This
complements the compiler's built-in `./scargox add` / `./scargox
libs` with an index, search, a lockfile and hash verification.

```sh
python3 tooling-plus/scargox_pkg.py index                 # -> tooling-plus/registry.json
python3 tooling-plus/scargox_pkg.py list --search math
python3 tooling-plus/scargox_pkg.py info math
python3 tooling-plus/scargox_pkg.py install math strings --dest myproject
python3 tooling-plus/scargox_pkg.py installed --dest myproject
python3 tooling-plus/scargox_pkg.py verify    --dest myproject   # sha256 vs lockfile
python3 tooling-plus/scargox_pkg.py remove strings --dest myproject
```

Install copies into `<dest>/scargox_packages/<name>.scargox` and
records name + sha256 in `<dest>/scargox-lock.json`. No network is
ever used; unknown or path-like package names are rejected.

## Tests

```sh
python3 tooling-plus/test_tooling.py
```

Real runs only: a full LSP session over stdio (initialize,
diagnostics on a broken then fixed document, completion, hover,
definition, symbols, shutdown), package index/install/verify/remove
in a temp project, and debugger breakpoint/watch/trace runs of
`samples/demo.scargox` through the real compiler.
