"""Refinement type prototype: type Month = i64 where 1<=self<=12.
Runtime boundary check here; compile-time literal rejection needs parser."""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
from diagnostics import diagnostic
class Refinement:
    def __init__(self,name,lo,hi): self.name,self.lo,self.hi=name,lo,hi
    def check(self,v):
        if self.lo<=v<=self.hi: return {"ok":True,"value":v,"type":self.name}
        return {"ok":False,"error":diagnostic("refinement_out_of_range",
            f"{v} is not a valid {self.name} ({self.lo}..{self.hi})",
            fix=f"validate input before constructing {self.name}")}

if __name__=="__main__":
    Month=Refinement("Month",1,12)
    assert Month.check(12)["ok"] and not Month.check(13)["ok"]
    print(Month.check(13)); print("refinement OK")
