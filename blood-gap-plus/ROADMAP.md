# Roadmap to close the gaps (effort honesty, no fake claims)

Order = value/effort for Scargox users + agents. All additions-only until
Vihan approves compiler integration; nothing here modifies existing files.

1. **Agent skill + signatures + guide** (days): ship `agent/SKILL.md`,
   generate signatures from libraries/ in CI, add `scargox guide` printing
   GUIDE.md. Cheapest, Blood's most copyable win.
2. **Property tests + replay** (1–2 wks): port `property/` logic into a
   `testing` library addition + `scargox test` runner verb; shrink ints,
   strings, lists; print replay token. Model checker as library next.
3. **Effects checker** (2–4 wks): first annotation comments (this prototype),
   then real `needs/fails` in parser+validate.scargox; provide-swap needs
   builtin indirection — bigger. Start with checker-only (review value).
4. **Incremental check/test selection** (2–4 wks): content-hash per file +
   fn-level deps in check; cache in ~/.cache/scargox with size cap.
5. **Refinement types** (2–3 wks): `type Month = i64 where …` in parser,
   literal check in validate, `.check` boundary builtin.
6. **Structured concurrency** (month+): scope/race/all over fork/thread pool
   + deterministic scheduler for tests. Needs runtime design first.
7. **Derive** (month+): `@derive(json/cli/http)` codegen from records.
8. **WASM backend** (months): new codegen target in selfhost (this folder's
   emitter proves encoding + Node execution for arithmetic subset only);
   then runtime subset, then size benchmark vs Rust honestly.
9. **GPU UI** (months): wgpu/Vulkan + Wayland/XCB + text shaping; or
   pragmatic step: TUI kit first (terminal is far cheaper than GPU UI).
10. **Stdlib depth**: pg/redis/grpc/otel/zstd/regex as real Scargox libs,
    one at a time with tests — depth over adding library #904.
11. **SIMD surface / bench-profile-lint verbs**: after wasm/effects.

Not feasible additions-only: GPU UI, real wasm backend, compile-time
effects resolution, query-based incremental compiler. Prototypes mark
exactly where the compiler seam is.
