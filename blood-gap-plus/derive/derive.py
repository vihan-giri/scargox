"""@derive prototype: one record spec -> JSON codec + CLI + HTTP routes.
Generates executable Python (proof) and Scargox-shaped text (target shape).
Blood equivalent: @derive(std.Json/http.Api/sql.Row/cli)."""
import json
def derive(spec):
    name,fields=spec["name"],spec["fields"]  # fields: {name:type}
    py=[f"class {name}:",
        "    def __init__(self,"+", ".join(fields)+"):",
        *[f"        self.{f}={f}" for f in fields],
        "    def to_json(self): return __import__('json').dumps({"+", ".join(f"'{f}':self.{f}" for f in fields)+"})",
        "    @classmethod",
        "    def from_json(cls,s): d=__import__('json').loads(s); return cls("+", ".join(f"d['{f}']" for f in fields)+")"]
    routes=[f"GET /{name.lower()}s/{{id}} -> {name}",f"POST /{name.lower()}s -> {name}"]
    cli=" ".join(f"--{f} <{t}>" for f,t in fields.items())
    scargox=f"// @derive(json, http, cli)\nrecord {name} {{ "+", ".join(fields)+" }"
    return {"python":"\n".join(py),"routes":routes,"cli":cli,"scargox":scargox}
if __name__=="__main__":
    out=derive({"name":"User","fields":{"id":"i64","name":"str"}})
    ns={}; exec(out["python"],ns); u=ns["User"].from_json('{"id":42,"name":"Ada"}')
    assert json.loads(u.to_json())=={"id":42,"name":"Ada"}
    print(out["scargox"]); print(out["routes"]); print("derive OK: codec round-trips, routes+CLI generated")
