#!/usr/bin/env python3
"""Structured concurrency over real Scargox programs.

Each task is a real .scargox program, compiled once to a native binary
with the real compiler (cached by source-content hash) and run as a
child process. The structured guarantees are enforced, not simulated:

  Scope        fork() children; leaving the scope waits for ALL of them;
               an exception in the body cancels and reaps every child;
               child failures aggregate into ScopeError. No orphans.
  all_tasks    run in parallel, wait for all, results in input order;
               any failure -> ScopeError after all have settled.
  race         first to finish wins; losers are killed (process group)
               and reaped before race returns.
  race_ok      first SUCCESS wins; early failures are tolerated; if all
               fail, ScopeError. Losers cancelled as in race.
  with_timeout task exceeding the limit is killed and reaped;
               raises TaskTimeout carrying the partial result.
  par_map      one program run per input, bounded parallelism, results
               in input order; a failure cancels the rest.

Cancellation is real: SIGTERM to the child's process group, SIGKILL
after a grace period. Tests prove a cancelled worker never writes its
completion marker file.

Honest limits: tasks are OS processes (compiled Scargox binaries), not
in-language async tasks — there is no `scope/fork` syntax in Scargox
itself yet (example/scoped_fork.scargox shows the closest in-language
pattern with fork_process/shared_zeros/wait_children). No deterministic
virtual-time scheduler: sleep_ms inside a native binary is wall-clock,
so timing tests use generous margins. Structured concurrency *inside*
one program still needs compiler/runtime work.
"""
import hashlib, os, pathlib, signal, subprocess, tempfile, time
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_CACHE = pathlib.Path(tempfile.gettempdir()) / "scargox-structured-cache"


@dataclass
class TaskSpec:
    name: str
    source: str                 # path to .scargox file
    args: list = field(default_factory=list)


@dataclass
class Result:
    name: str
    returncode: int
    stdout: str
    stderr: str
    elapsed: float
    cancelled: bool = False
    timed_out: bool = False

    @property
    def ok(self):
        return self.returncode == 0 and not self.cancelled


class ScopeError(Exception):
    def __init__(self, results):
        self.results = results
        failed = [r.name for r in results if not r.ok]
        super().__init__(f"structured scope failed: {failed}")


class TaskTimeout(Exception):
    def __init__(self, result):
        self.result = result
        super().__init__(f"task {result.name} timed out")


def compile_task(source, cache_dir=DEFAULT_CACHE, root=ROOT) -> pathlib.Path:
    """Compile a .scargox program to a native binary, cached by content."""
    src = pathlib.Path(source).resolve()
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    cache_dir = pathlib.Path(cache_dir); cache_dir.mkdir(parents=True, exist_ok=True)
    binary = cache_dir / f"{src.stem}-{digest}"
    if not binary.exists():
        tmp = binary.with_suffix(".tmp")
        r = subprocess.run([str(root / "scargox"), "build", str(src), "-o", str(tmp)],
                           capture_output=True, text=True, cwd=root, timeout=180)
        if r.returncode != 0:
            raise RuntimeError(f"compiling {src} failed: {r.stdout} {r.stderr}")
        tmp.replace(binary)
    return binary


class Handle:
    def __init__(self, spec: TaskSpec, cache_dir=DEFAULT_CACHE):
        binary = compile_task(spec.source, cache_dir)
        self.spec = spec
        self.started = time.monotonic()
        self.cancelled = False
        self.proc = subprocess.Popen(
            [str(binary), *[str(a) for a in spec.args]],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            start_new_session=True)

    def poll(self):
        return self.proc.poll()

    def cancel(self, grace=1.0):
        if self.proc.poll() is not None:
            return
        self.cancelled = True
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            self.proc.wait(timeout=grace)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.proc.wait()

    def result(self) -> Result:
        out, err = self.proc.communicate()
        return Result(self.spec.name, self.proc.returncode, out, err,
                      time.monotonic() - self.started, cancelled=self.cancelled)


class Scope:
    """with Scope() as s: s.fork(spec); ...  # waits for all on exit"""
    def __init__(self, cache_dir=DEFAULT_CACHE):
        self.cache_dir = cache_dir
        self.handles = []
        self.results = []

    def fork(self, spec: TaskSpec) -> Handle:
        h = Handle(spec, self.cache_dir)
        self.handles.append(h)
        return h

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            for h in self.handles:
                h.cancel()
        self.results = [h.result() for h in self.handles]  # always reaped
        if exc_type is None and any(not r.ok for r in self.results):
            raise ScopeError(self.results)
        return False


def _wait_any(handles, deadline=None):
    while True:
        for h in handles:
            if h.poll() is not None:
                return h
        if deadline is not None and time.monotonic() > deadline:
            return None
        time.sleep(0.005)


def all_tasks(specs, cache_dir=DEFAULT_CACHE):
    with Scope(cache_dir) as scope:
        for spec in specs:
            scope.fork(spec)
    return scope.results


def race(specs, cache_dir=DEFAULT_CACHE) -> Result:
    handles = [Handle(s, cache_dir) for s in specs]
    winner = _wait_any(handles)
    for h in handles:
        if h is not winner:
            h.cancel()
    results = {h.spec.name: h.result() for h in handles}
    return results[winner.spec.name]


def race_ok(specs, cache_dir=DEFAULT_CACHE) -> Result:
    handles = [Handle(s, cache_dir) for s in specs]
    pending, failures = list(handles), []
    try:
        while pending:
            done = _wait_any(pending)
            pending.remove(done)
            r = done.result()
            if r.ok:
                return r
            failures.append(r)
        raise ScopeError(failures)
    finally:
        for h in pending:
            h.cancel()
            h.result()


def with_timeout(spec, timeout, cache_dir=DEFAULT_CACHE) -> Result:
    h = Handle(spec, cache_dir)
    if _wait_any([h], deadline=time.monotonic() + timeout) is None:
        h.cancel()
        r = h.result(); r.timed_out = True
        raise TaskTimeout(r)
    return h.result()


def par_map(source, inputs, max_parallel=4, cache_dir=DEFAULT_CACHE, name="par"):
    """Run `source` once per input (input = arg list or single value)."""
    specs = [TaskSpec(f"{name}[{i}]", source,
                      list(inp) if isinstance(inp, (list, tuple)) else [inp])
             for i, inp in enumerate(inputs)]
    results = [None] * len(specs)
    running, nxt = {}, 0
    try:
        while nxt < len(specs) or running:
            while nxt < len(specs) and len(running) < max_parallel:
                running[Handle(specs[nxt], cache_dir)] = nxt; nxt += 1
            done = _wait_any(list(running))
            idx = running.pop(done)
            results[idx] = done.result()
            if not results[idx].ok:
                raise ScopeError([r for r in results if r])
    except BaseException:
        for h in running:
            h.cancel(); h.result()
        raise
    return results
