"""Follow-up on a known brief. Only the instruction card changes."""
import json
from pathlib import Path
import sys
from study import packet,sha,check,here,freeze

order=["plain","ascii","han","han","ascii","plain"]
short={
"plain":"""Typed Python subset. Zeroed buffer(n), u64 indices. First assignment declares per block. say(text), write(buf).
from util import show
def main():
 h=buffer(8)
 for b in chunks(512):
  for v in b:h[u64(v)%8]=v
 for i in range(8):
  if h[i]>9:h[i]=0
 show(h)
 return 0
""",
}
for mode,prefix in [("ascii","@?U="),("han","每如无回")]:
    f,c,u,r=prefix
    short[mode]=f"""Typed braces. Zeroed buffer(n), u64 indices. First assignment declares per block. say(text), write(buf).
from util import show
{{h=buffer(8);{f}b:chunks(512){{{f}v:b{{h[{u}(v)%8]=v}}}}{f}i 8{{{c}h[i]>9{{h[i]=0}}}}show(h);{r}0}}
"""

def materials(m):
    return {**packet(m),"card.txt":short[m]}

if __name__=="__main__":
    action=sys.argv[1]
    if json.loads((here/"freeze.json").read_text())!=freeze(): raise ValueError("protocol changed")
    if action=="prepare":
        for i,m in enumerate(order):
            d=Path(sys.argv[2])/str(i)
            d.mkdir(parents=True)
            for k,s in materials(m).items():
                (d/k).write_text(s)
                print(i,k,sha(s.encode()))
    else:
        saved=json.loads((here/"short-answers.json").read_text()) if action=="replay" else None
        rows=[]
        for i,m in enumerate(order):
            d=None if saved else Path(sys.argv[2])/str(i)
            row={"mode":m,**{f:saved[i][f] if saved else (d/(f+".src")).read_text() for f in ("main","view")}}
            row["host"]=check(row,False)
            row["arm"]=check(row,True)
            rows.append(row)
        if saved and saved!=rows: raise ValueError("results changed")
        print(json.dumps(rows,ensure_ascii=False,indent=2))
