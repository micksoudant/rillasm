"""Compile one checked module per distinct draft. Exercise the exported C ABI."""
import functools
import random
import subprocess as sp
import tempfile
from pathlib import Path
from kernels import A,B,build,parse,decode_safe,line,digest,render,value,MASK

PUBLIC=[(1,3,2),(4,2,4),(17,5,0)]
ROUTES={"x86":("x86-64","gcc"),"direct":("avx2","direct"),"arm":("aarch64","gcc")}


def vectors():
    r=random.Random(920317)
    edges=[0,1,2,3,15,16,30,31,32,33,63,64,127,255,65535,65536,2**31-1,2**31,MASK-1,MASK]
    xs=edges+[r.getrandbits(32) for _ in range(257-len(edges))]
    ys=[edges[(7*i+4)%len(edges)] for i in range(len(edges))]+[r.getrandbits(32) for _ in range(257-len(edges))]
    ys[5]=xs[5]
    return xs,ys,edges+[xs[22],ys[11],r.getrandbits(32)]


def brief(rows):
    return "B" if rows[0] in B else ""


def public(rows,mode,raw):
    lines=raw.strip().splitlines()
    if len(lines)!=len(rows):
        return "need seven lines\n"
    errors=[]
    for i,(row,source) in enumerate(zip(rows,lines)):
        src,tree=decode_safe(mode,row,source)
        if not src:
            errors.append(f"{i+1} {tree}")
            continue
        for x,y,k in PUBLIC:
            got=render(tree,"",dict(x=x,y=y,u=x,v=y,k=k))
            want=value(brief(rows)+row[0],x,y,k)
            if got!=want:
                errors.append(f"{i+1} lane x/u={x} y/v={y} k={k} got {got} need {want}")
                break
    return (", ".join(errors) if errors else "ok")+"\n"


@functools.lru_cache(None)
def harness(phase,order):
    # Expected values are computed independently in Python, not from compiler ASTs.
    rows=A if phase=="A" else B
    xs,ys,ks=vectors()
    def array(name,vs):
        return "static const uint32_t "+name+"[]={"+",".join(str(x)+"u" for x in vs)+"};\n"
    text='#include "api.h"\n#include <stdio.h>\n'+array("xs",[9,*xs])+array("ys",[7,*ys])+array("ks",ks)
    body='uint32_t dst[260],*o=dst+1; const uint32_t *x=xs+1,*y=ys+1;\n'
    lengths=[*range(35),63,64,65,127,128,129,255,256,257]
    text+=array("lengths",lengths)
    for pos,ix in enumerate(order):
        name,roles,store,*_=rows[ix]
        expected=[]
        for k in ks:
            lanes=[value(("" if phase=="A" else "B")+name,x,y,k) for x,y in zip(xs,ys)]
            expected.extend(lanes if store else [sum(lanes[:n])&MASK for n in lengths])
        text+=array("e"+str(pos),expected)
        args=",".join((["o"] if store else [])+[dict(u="x",v="y").get(c,c) for c in roles]+["n"])
        call=f"rill_{name}({args})"
        body+=f"""{{ int ok=1;
for(unsigned j=0;j<{len(ks)};j++) for(unsigned h=0;h<{len(lengths)};h++) {{
 unsigned k=ks[j],n=lengths[h];
"""
        if store:
            body+=f""" const uint32_t *w=e{pos}+257*j;
 for(unsigned i=0;i<n;i++) o[i]=~w[i];
 o[-1]=o[n]=12345;
 {call};
 if(o[-1]!=12345||o[n]!=12345) ok=0;
 for(unsigned i=0;i<n;i++) if(o[i]!=w[i]) ok=0;
"""
        else:
            body+=f" if({call}!=e{pos}[{len(lengths)}*j+h]) ok=0;\n"
        body+='} putchar(ok?49:48); }\n'
    return text+'int main(void){\n'+body+'return 0;}\n'


@functools.lru_cache(None)
def execute(phase,order,src):
    funcs=parse(src)
    head=build.header(funcs)
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/"api.h").write_text(head)
        (d/"test.c").write_text(harness(phase,order))
        for tag,(target,backend) in ROUTES.items():
            asm=build.assemble(funcs,backend,target,4)[0]
            (d/"app.s").write_text(asm)
            runner=build.runner(target)
            sp.run([build.compiler(target),"-O2",*(["-static"] if runner else []),
                    d/"test.c",d/"app.s","-o",d/"test"],check=True,timeout=60)
            out=sp.run([*runner,d/"test"],text=True,capture_output=True,timeout=15,check=True)
            if out.stderr or len(out.stdout)!=7:
                raise ValueError(out)
            results[tag]=dict(asm=digest(asm),passed=out.stdout)
    return dict(header=digest(head),routes=results)


def score(phase,order,mode,raw):
    rows=[(A if phase=="A" else B)[i] for i in order]
    lines=raw.strip().splitlines()
    if len(lines)!=7:
        return dict(ok=[False]*7,errors=["line count"],source=digest(raw))
    src=[]
    errors=[]
    for row,text in zip(rows,lines):
        code,t=decode_safe(mode,row,text)
        errors.append(None if code else t)
        # Fill invalid definitions only to allow separate scoring of the other lines.
        src.append(code or line("ordinary",row))
    module="\n".join(src)+"\n"
    data=execute(phase,tuple(order),module)
    ok=[not e and all(t["passed"][i]=="1" for t in data["routes"].values()) for i,e in enumerate(errors)]
    return dict(ok=ok,errors=errors,source=digest(raw),expanded=digest(module),**data)
