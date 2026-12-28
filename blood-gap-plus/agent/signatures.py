"""Generate machine-readable signature index from Scargox libraries/.
Blood ships ~26,900 lines of signatures so agents need not read sources."""
import pathlib,re,json
ROOT=pathlib.Path(__file__).resolve().parents[2]
FN=re.compile(r"^fn\s+(\w+)\s*\(([^)]*)\)",re.M)
def scan():
    sigs=[]
    for p in sorted((ROOT/"libraries").glob("*.scargox")):
        for name,args in FN.findall(p.read_text(errors="ignore")):
            sigs.append({"lib":p.stem,"fn":name,"args":args.strip()})
    return sigs
if __name__=="__main__":
    sigs=scan(); out=pathlib.Path(__file__).with_name("signatures.json")
    out.write_text(json.dumps(sigs))
    print(f"{len(sigs)} signatures from libraries/ -> {out.name}; sample: {sigs[:3]}")
    assert len(sigs)>1000
