"""Effects checker prototype for Scargox source.
Annotation (comment, so existing compiler still parses the file):
    // needs: Fs Clock
    // fails: IoError
    fn load() { ... read("x") ... }
Detects undeclared service use, transitively through user functions.
Blood equivalent: needs{}/fails{} in signature + provide{} swap.
This is a checker only; compile-time resolution needs compiler work."""
import re, sys
BUILTIN_SERVICE={"read":"Fs","read_file":"Fs","save":"Fs","write_file":"Fs","append_file":"Fs",
 "delete_file":"Fs","list_dir":"Fs","file_exists":"Fs","time_ms":"Clock","sleep_ms":"Clock",
 "https_get":"Net","tcp_listen":"Net","tcp_accept":"Net","random_range":"Random",
 "seed_random":"Random","env":"Env","run_cmd":"Process","input":"Console","ask":"Console"}
FN=re.compile(r"fn\s+(\w+)\s*\([^)]*\)\s*\{")
CALL=re.compile(r"\b(\w+)\s*\(")
ANN=re.compile(r"//\s*(needs|fails):\s*([A-Za-z, ]+)")

def parse(src):
    fns={}; pending={"needs":set(),"fails":set()}
    lines=src.splitlines(); i=0
    while i<len(lines):
        m=ANN.search(lines[i])
        if m: pending[m.group(1)]={s.strip() for s in m.group(2).split(",") if s.strip()}
        f=FN.search(lines[i])
        if f:
            depth=lines[i].count("{")-lines[i].count("}"); body=[lines[i]]; start=i
            while depth>0 and i+1<len(lines):
                i+=1; body.append(lines[i]); depth+=lines[i].count("{")-lines[i].count("}")
            fns[f.group(1)]={"needs":pending["needs"],"fails":pending["fails"],
                              "body":"\n".join(body),"line":start+1}
            pending={"needs":set(),"fails":set()}
        i+=1
    return fns

def check_source(src):
    fns=parse(src); errors=[]
    # direct + transitive needs via fixpoint
    inferred={n:{BUILTIN_SERVICE[c] for c in CALL.findall(f["body"]) if c in BUILTIN_SERVICE}
              for n,f in fns.items()}
    changed=True
    while changed:
        changed=False
        for n,f in fns.items():
            for c in CALL.findall(f["body"]):
                if c in inferred and not inferred[c]<=inferred[n]:
                    inferred[n]|=inferred[c]; changed=True
    for n,f in fns.items():
        for svc in sorted(inferred[n]-f["needs"]):
            errors.append({"code":"effect_undeclared","fn":n,"service":svc,"line":f["line"],
              "message":f"{n} uses {svc} but does not declare it",
              "fix":f"add '// needs: {svc}' above fn {n} (or provide a fake in tests)"})
    return errors

class Provide:
    """provide{} swap registry: tests replace Fs/Clock with fakes."""
    def __init__(self): self.impl={}
    def provide(self,service,impl): self.impl[service]=impl; return self
    def get(self,service): return self.impl[service]

if __name__=="__main__":
    bad="fn load() { return read(\"page.txt\") }\n// needs: Fs\nfn ok() { return read(\"x\") }\nfn wrap() { return load() }"
    errs=check_source(bad); print(errs)
    assert {(e["fn"],e["service"]) for e in errs}=={("load","Fs"),("wrap","Fs")}  # transitive
    good="// needs: Fs\nfn load() { return read(\"x\") }"
    assert check_source(good)==[]
    p=Provide().provide("Fs",{"page.txt":"50"}); assert p.get("Fs")["page.txt"]=="50"
    print("effects OK: undeclared+transitive caught, declared passes, provide swap works")
