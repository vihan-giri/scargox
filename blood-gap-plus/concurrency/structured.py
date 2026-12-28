"""Structured concurrency prototype with deterministic virtual time.
scope waits for all; race takes first and cancels rest; timeout bounds.
Blood equivalent: scope/fork/all/race/with_timeout + Tasks.Deterministic.
Tasks here are (delay_ms, value) — scheduler semantics, not OS threads."""
def race(tasks):
    delay,value=min(tasks,key=lambda t:t[0])
    return {"value":value,"finished_at":delay,"cancelled":len(tasks)-1}
def all_tasks(tasks):
    return {"values":[v for _,v in tasks],"finished_at":max(d for d,_ in tasks)}
def with_timeout(task,limit):
    delay,value=task
    return {"ok":delay<=limit,"value":value if delay<=limit else None,"finished_at":min(delay,limit)}
if __name__=="__main__":
    assert race([(40,"primary"),(10,"replica")])["value"]=="replica"
    assert all_tasks([(40,"a"),(10,"b")])["finished_at"]==40
    assert not with_timeout((50,"x"),30)["ok"] and with_timeout((10,"x"),30)["ok"]
    print("concurrency OK: race/all/timeout deterministic, no real waiting")
