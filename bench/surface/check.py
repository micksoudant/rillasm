"""Compare complete single-file spellings, C headers, backend routes and assembly."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from agent.dense import parse, pack, unpack, compact
from forms import expand
from build import assemble, header


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def measure(path):
    src=path.read_text(encoding="utf-8")
    funcs=parse(src)
    variants=dict(authored=src,compact=compact(src,funcs),expanded=expand(src,funcs))
    programs=variants.copy()
    for mode in ("ascii","han"):
        for short in (False,True):
            name=mode+("_short" if short else "")
            variants[name]=pack(src,mode,short)
            programs[name]=unpack(variants[name],mode)
    targets=["x86-64","portable","dispatch","avx2","native"]
    if path.stem!="skylark":
        targets.append("aarch64")
    routes={t:("auto",t,4) for t in targets}
    if path.stem=="kernels":
        routes.update({f"direct-{w}":("direct","avx2",w) for w in (1,2,4,8)})
        routes["gcc-avx2"]=("gcc","avx2",4)
    reference=header(funcs)
    assembly={}
    for name,text in programs.items():
        parsed=parse(text)
        if header(parsed)!=reference:
            raise ValueError((path,name,"header drift"))
        for route,args in routes.items():
            code,backends=assemble(parsed,*args)
            if args[0]=="direct" and set(backends.values())!={"avx2"}:
                raise ValueError((path,name,route,"fallback"))
            result=dict(sha256=sha(code),backends=backends)
            if assembly.setdefault(route,result)!=result:
                raise ValueError((path,name,route,"assembly or backend drift"))
    return dict(variants=variants,verified=list(programs),assembly=assembly,header=sha(reference))


if __name__=="__main__":
    paths=[p for pattern in ("apps/*.rill","examples/*.rill") for p in sorted(ROOT.glob(pattern))]
    with ProcessPoolExecutor(max_workers=4) as pool:
        corpus={p.relative_to(ROOT).as_posix():row for p,row in zip(paths,pool.map(measure,paths),strict=True)}
    counted=json.loads(sp.check_output(["node",HERE.parent/"density/count.cjs"],
                                       input=json.dumps(corpus).encode()))
    for name,r in corpus.items():
        counted["programs"][name]["header"]=r["header"]
    print(json.dumps(counted,indent=2))
