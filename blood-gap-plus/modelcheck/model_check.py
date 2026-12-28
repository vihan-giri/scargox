"""Finite model checking prototype: BFS every reachable state,
shortest path to a violation. Blood equivalent: verify library."""
from collections import deque

def check(initial, actions, invariant, max_states=100000):
    """actions(state)->[(name,next_state)]. invariant(state)->bool."""
    q=deque([(initial,[])]); seen={initial}
    while q:
        state,path=q.popleft()
        if not invariant(state):
            return {"ok":False,"states":len(seen),"counterexample":path,"bad_state":state}
        for name,nxt in actions(state):
            if nxt not in seen:
                seen.add(nxt); q.append((nxt,path+[name]))
                if len(seen)>max_states: return {"ok":None,"states":len(seen),"note":"bound hit"}
    return {"ok":True,"states":len(seen)}

def airlock(buggy=False):
    # state=(inner_open, outer_open); doors must never both be open
    def actions(s):
        i,o=s; out=[]
        if not i and (buggy or not o): out.append(("open_inner",(True,o)))
        if not o and (buggy or not i): out.append(("open_outer",(i,True)))
        if i: out.append(("close_inner",(False,o)))
        if o: out.append(("close_outer",(i,False)))
        return out
    return check((False,False),actions,lambda s: not(s[0] and s[1]))

if __name__=="__main__":
    good=airlock(False); bad=airlock(True); print(good); print(bad)
    assert good["ok"] and not bad["ok"] and len(bad["counterexample"])==2
    print("modelcheck OK: safe airlock proven over all states, buggy one refuted in 2 steps")
