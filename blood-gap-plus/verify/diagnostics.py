"""Structured diagnostics prototype: stable code + exact fix + JSON.
Scargox already has friendly line:col/underline/solution/--json;
Blood's edge is stable codes agents can match on. This adds that layer."""
import json
CODES={"effect_undeclared":"declare the service or provide a fake",
 "refinement_out_of_range":"check the value at the boundary with .check",
 "property_failed":"replay the shrunk case, then fix the function"}
def diagnostic(code,message,line=None,fix=None):
    return {"code":code,"message":message,"line":line,
            "fix":fix or CODES.get(code,"see guide"),"severity":"error"}
def render(d):
    loc=f":{d['line']}" if d["line"] else ""
    return f"error[{d['code']}]{loc}: {d['message']}\n  fix: {d['fix']}"
if __name__=="__main__":
    d=diagnostic("effect_undeclared","load uses Fs but does not declare it",line=3)
    print(render(d)); print(json.dumps(d)); assert d["code"] in CODES
    print("diagnostics OK")
