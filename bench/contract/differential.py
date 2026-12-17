"""Reproduce the independent review grid, then run all changed lowerings."""
import hashlib
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
PREFIX="""def main():
 x:f32=2
 y:f64=1
 a:u8=3
 b:u16=65535
 n:i32=-9
 i=0
 s="a"
"""


def cases():
    atoms=["1.5","x","y","1","-1.5","~1","3.0+1.5","2+2","a","b","n","i","s",
           "False","True","1<3","not a","not 0","1.0<x","0 and 1","a if True else 1",
           "(1 if True else 3.2)","f64(2.0)","f32(1.0)","[1]","None","z","+x","x<1<2","bad()","i[1]","1j"]
    pairs=["({})+({})","({})/({})","({})<({})","({}) if True else ({})",
           "({}) and ({})","({})%({})","({})<<({})"]
    rng=random.Random(9217)
    values=atoms+[fmt.format(a,b) for a in atoms for b in atoms for fmt in pairs]
    values.extend(rng.choice(pairs).format(rng.choice(atoms),rng.choice(values[:1000])) for _ in range(400))
    return list(dict.fromkeys(fmt.format(x) for fmt in ("z={}","if {}:print(1)","print({})") for x in values))


def lower(root):
    sys.path.insert(0,str(root/"skills/rillasm/scripts"))
    import language
    results={}
    for stmt in cases():
        try:
            body=language.parse(PREFIX+" "+stmt+"\n return 0\n")["main"].body
            results[stmt]={"body":body}
        except language.Error as e:
            results[stmt]={"code":e.info["code"]}
    return results


def program(changes):
    funcs=[]
    for i,stmt in enumerate(changes):
        if stmt.startswith("z="):
            stmt+="; print(z)"
        elif stmt.startswith("if "):
            stmt+="\n else:print(0)"
        funcs.append(PREFIX.replace("main()",f"case{i}()")+" "+stmt+"\n")
    calls="".join(f" case{i}()\n" for i in range(len(funcs)))
    return ("".join(funcs)+"def main():\n"+calls+" return 0\n").encode()


def compare(before):
    def collect(root):
        return json.loads(sp.check_output([sys.executable,"-S","-B",__file__,root,"lower"]))
    old,new=collect(before),collect(ROOT)
    if old.keys()!=new.keys():
        raise ValueError("case drift")
    added=[s for s in old if "code" in old[s] and "body" in new[s]]
    lost={s:new[s]["code"] for s in old if "body" in old[s] and "code" in new[s]}
    changed=[s for s in old if "body" in old[s] and "body" in new[s] and old[s]!=new[s]]
    if any(v!="E_MISMATCH" or " if True else " not in s for s,v in lost.items()):
        raise ValueError(lost)
    src=program(changed)
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        for target in ("x86-64","aarch64"):
            for name,root in [("before",before),("after",ROOT)]:
                data=sp.check_output([root/"rill","run","-","--target",target],cwd=tmp,input=src,timeout=30)
                if len(data.splitlines())!=len(changed):
                    raise ValueError("missing output")
                results[target+"-"+name]=hashlib.sha256(data).hexdigest()
    if len(set(results.values()))!=1:
        raise ValueError(results)
    return dict(baseline="71198c5",cases=len(old),accepted_before=sum("body" in v for v in old.values()),
                accepted_after=sum("body" in v for v in new.values()),new=len(added),lost=lost,
                changed=len(changed),program=hashlib.sha256(src).hexdigest(),outputs=results)


if __name__=="__main__":
    base=Path(sys.argv[1]).resolve()
    if len(sys.argv)==3 and sys.argv[2]=="lower":
        print(json.dumps(lower(base)))
    else:
        print(json.dumps(compare(base),indent=2))
