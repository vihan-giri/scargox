"""Incremental check / test-selection prototype.
Content-hash files; a test reruns only if a file it depends on changed.
Blood equivalent: query-based blood check + blood test skipping."""
import hashlib, json, pathlib

def digest(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

class Incremental:
    def __init__(self,cache_path): self.cache_path=pathlib.Path(cache_path)
    def select(self,tests):
        """tests: {name:[dep files]} -> (to_run, skipped); updates cache."""
        cache=json.loads(self.cache_path.read_text()) if self.cache_path.exists() else {}
        run,skip=[],[]
        for name,deps in tests.items():
            sig={d:digest(d) for d in deps}
            (skip if cache.get(name)==sig else run).append(name); cache[name]=sig
        self.cache_path.write_text(json.dumps(cache)); return run,skip

if __name__=="__main__":
    import tempfile,os
    d=tempfile.mkdtemp(); a=os.path.join(d,"a.scargox"); b=os.path.join(d,"b.scargox")
    pathlib.Path(a).write_text("x=1"); pathlib.Path(b).write_text("y=2")
    inc=Incremental(os.path.join(d,"cache.json")); tests={"test_a":[a],"test_b":[b]}
    assert inc.select(tests)==(["test_a","test_b"],[])
    assert inc.select(tests)==([],[ "test_a","test_b"])
    pathlib.Path(a).write_text("x=2")
    assert inc.select(tests)==(["test_a"],["test_b"])
    print("incremental OK: unchanged tests skipped, only affected rerun")
