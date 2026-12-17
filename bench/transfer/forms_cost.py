"""Measure syntax alternatives on every demo and every short-profile finalist."""
import json
from pathlib import Path
import subprocess as sp
import sys
from study import HERE,digest
from metrics import JS
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from agent.dense import pack,unpack
from forms import compact,inline
from language import parse
from build import assemble,header


def corpus():
    for path in sorted((ROOT/"apps").glob("*.rill")):
        yield "apps",path.stem,path.read_text()
    for model in ("astra","sol"):
        for key,row in json.loads((HERE/model/"answers.json").read_bytes()).items():
            if key.endswith("b"):
                for e in row:
                    if e.get("public"):
                        yield model,key+"/"+str(e["task"]),e["source"]


def report():
    data={}
    cache={}
    def assembly(src,targets):
        key=src,tuple(targets)
        if key not in cache:
            f=parse(src)
            cache[key]=dict(header=digest(header(f)),**{
                t:digest(assemble(f,"auto",t,4)[0]) for t in targets})
        return cache[key]
    strings=[]
    entries=[]
    for group,key,src in corpus():
        targets=["x86-64","dispatch"] if key=="skylark" else ["x86-64","aarch64"]
        ordinary=compact(src,parse(src))
        forms={"authored":src,"compact":ordinary,"inline":inline(ordinary),
               "ascii":pack(src,"ascii"),"han":pack(src,"han")}
        expected=assembly(src,targets)
        result=data.setdefault(group,{})[key]=dict(checks=expected,forms={})
        for mode,code in forms.items():
            text=unpack(code,mode) if mode in ("ascii","han") else code
            if assembly(text,targets)!=expected:
                raise ValueError((group,key,mode))
            strings.append(code)
            item=result["forms"][mode]=dict(sha256=digest(code))
            entries.append(item)
    costs=json.loads(sp.check_output(["node","-e",JS],input=json.dumps(strings).encode()))
    for enc,counts in costs.items():
        for item,n in zip(entries,counts,strict=True):
            item[enc]=n
    return data


if __name__=="__main__":
    print(json.dumps(report(),indent=2))
