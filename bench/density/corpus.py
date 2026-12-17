"""Generate verified source variants and separate, uncompiled lexical controls."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tokenize
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from agent.dense import parse, pack, unpack, compact, DIALECTS
from build import assemble

def substitute(src,names,chars):
    table=dict(zip(names.split(),chars,strict=True))
    lines=src.splitlines(keepends=True)
    for t in reversed(list(tokenize.generate_tokens(io.StringIO(src).readline))):
        if t.type==tokenize.NAME and t.string in table:
            n,i=t.start
            row=lines[n-1]
            lines[n-1]=row[:i]+table[t.string]+row[t.end[1]:]
    return "".join(lines)

def measure(p):
    original=p.read_text()
    expr=compact(original,parse(original))
    variants={"authored":original,"compact":expr}
    programs={"authored":original,"compact":expr}
    for mode in DIALECTS:
        for use_short in [False,True]:
            label=mode+("_short" if use_short else "")
            variants[label]=pack(original,mode,use_short)
            programs[label]=unpack(variants[label],mode)
    for label,chars in [("ascii_keywords","IOFNJKMGRXPSLT"),("han_keywords","如或每在与别当定回非断下再真")]:
        variants[label]=substitute(original,"if or for in and else while def return not break continue elif True",chars)
    for label,chars in [("ascii_calls","UILSRT"),("han_calls","无整取存读写"),("greek_calls","υιλσρτ")]:
        variants[label]=substitute(original,"u64 i64 load64 save64 load32 save32",chars)
    hashes={}
    targets=["x86-64"]
    if p.stem in ("wc","base64","scan","lines"): targets.append("dispatch")
    if p.stem=="kernels": targets.append("avx2")
    for target in targets:
        expected=None
        cache={}
        for label,src in programs.items():
            if src not in cache:
                code=assemble(parse(src),"direct" if target=="avx2" else "auto",target,4)[0]
                cache[src]=hashlib.sha256(code.encode()).hexdigest()
            if expected and cache[src]!=expected: raise ValueError((p,label,target,"assembly drift"))
            expected=cache[src]
        hashes[target]=expected
    return dict(variants=variants,verified=list(programs),assembly=hashes)

if __name__=="__main__":
    print(json.dumps({str(p.relative_to(ROOT)):measure(p) for pattern in ["apps/*.rill","examples/*.rill"]
                      for p in sorted(ROOT.glob(pattern))},ensure_ascii=False))
