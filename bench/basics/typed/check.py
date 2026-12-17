"""Reproduce the six-width ABI and numerical checks from the repository root."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from agent.kernel import compile_source
from language import parse
import build

TYPES={"u8":"B","u16":"H","u32":"I","u64":"Q","f32":"f","f64":"d"}
SIZES=(0,1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129)
BLOCKS=8
N=max(SIZES)
ROUTES={"x86-64":"gcc","portable":"gcc","avx2":"auto","aarch64":"gcc"}


def packed(t,*values):
    return struct.pack("<"+TYPES[t]*len(values),*values)


def fp(t,value):
    return struct.unpack("<"+TYPES[t],packed(t,value))[0]


def data(t,j):
    """Produce src, second array, scale, bias, map lanes, reduction terms and optional args."""
    width=int(t[1:])
    if t[0]=="u":
        modulus=1<<width
        high=modulus//2
        edges=[0,1,2,high-1,high,high+1,modulus-2,modulus-1]
        xs=edges+[(i*0x9e3779b97f4a7c15+83)%modulus for i in range(N-len(edges))]
        scale,bias=edges[-1-j],edges[(j+3)%BLOCKS]
        limit=edges[j]
        shift=[0,1,width-1,width,width+1,2*width-1,high,modulus-1][j]
        lanes=[(x*scale+bias)%modulus for x in xs]
        terms=[x//(1<<(shift%width)) if x>=limit else 0 for x in xs]
        return xs,xs[::-1],scale,bias,lanes,terms,(limit,shift)
    # The first three products distinguish index order from a reordered reduction.
    # (1+eps)*(1-eps)-1 rounds to zero only when multiplication rounds separately.
    large=2.**(26 if t=="f32" else 55)
    eps=2.**(-23 if t=="f32" else -52)
    source=[large,1.,-large,1+eps,-0.,0.,-13.25,2.5,fp(t,1/3)]
    xs=(source*N)[:N]
    ys=([1.,1.,1.,1-eps,3.,-4.,-1.,0.5,2.]*N)[:N]
    scale,bias=[(1-eps,-1.),(1.,-0.),(-1.,0.),(0.,-0.),
                (-0.5,3.),(2.,-7.),(0.125,large),(fp(t,1/3),1.)][j]
    lanes=[fp(t,fp(t,x*scale)+bias) for x in xs]
    terms=[fp(t,x*y) for x,y in zip(xs,ys)]
    return xs,ys,scale,bias,lanes,terms,()


def oracle(t):
    out=bytearray()
    for j in range(BLOCKS):
        xs,ys,scale,bias,lanes,terms,extra=data(t,j)
        out+=packed(t,*xs,*ys,scale,bias,*extra,*lanes)
        sums=[0]
        for term in terms:
            total=sums[-1]+term
            sums.append(fp(t,total) if t[0]=="f" else total%(1<<int(t[1:])))
        out+=packed(t,*(sums[n] for n in SIZES))
    return out


def pair(t):
    width=t[1:]
    if t[0]=="u":
        load="T limit,shift; take(&limit,sizeof(T)); take(&shift,sizeof(T));"
        emit=f"rill_gain{width}(x,out,scale,bias,y,n)"
        reduce=f"rill_rank{width}(limit,x,shift,n)"
    else:
        load=""
        emit=f"rill_affine{width}(x,scale,out,bias,n)"
        reduce=f"rill_energy{width}(x,y,n)"
    paint="" if t!="u32" else """
            for(int i=0;i<n;i++) { want[i]=bias; out[i]=~bias; }
            rill_paint(bias,out,n);
            check("paint",n,j,storage,expected,(n+2)*sizeof(T));
"""
    # Offset pointers exercise starts that are not vector aligned.
    return f"""
static void test_{t}(void) {{
    typedef {build.CTYPE[t]} T;
    T a[N+1],b[N+1],storage[N+2],expected[N+2],scale,bias,lanes[N];
    T *x=a+1,*y=b+1,*out=storage+1,*want=expected+1;
    const int lengths[]={{{','.join(map(str,SIZES))}}};
    for(int j=0;j<{BLOCKS};j++) {{
        take(x,sizeof(lanes)); take(y,sizeof(lanes));
        take(&scale,sizeof(T)); take(&bias,sizeof(T)); {load}
        take(lanes,sizeof(lanes));
        for(unsigned h=0;h<{len(SIZES)};h++) {{
            int n=lengths[h];
            T sum;
            take(&sum,sizeof(T));
            out[-1]=want[-1]=91; out[n]=want[n]=133;
            memcpy(want,lanes,n*sizeof(T));
            for(size_t i=0;i<n*sizeof(T);i++) ((unsigned char*)out)[i]=~((unsigned char*)want)[i];
            {emit};
            check("{t} map",n,j,storage,expected,(n+2)*sizeof(T));
            T got={reduce};
            check("{t} sum",n,j,&got,&sum,sizeof(T));
            {paint}
        }}
    }}
}}
"""


def digest(data):
    return hashlib.sha256(data if isinstance(data,bytes) else data.encode()).hexdigest()


def run(ordinary,compact):
    if list(ordinary)!=list(compact) or len(ordinary)!=13:
        raise ValueError("declarations")
    for k,f in ordinary.items():
        if ast.dump(f.tree)!=ast.dump(compact[k].tree):
            raise ValueError(k)
    header=build.header(ordinary)
    if header!=build.header(compact):
        raise ValueError("header mismatch")
    stream=b"".join(oracle(t) for t in TYPES)
    c=(HERE/"caller.c").read_text().replace("/*PAIR*/","".join(pair(t) for t in TYPES))
    c=c.replace("/*CALLS*/","".join(f"test_{t}();" for t in TYPES))
    report=dict(types=list(TYPES),kernels=len(ordinary),lengths=SIZES,blocks=BLOCKS,
                header=digest(header),caller=digest(c),oracle=digest(stream),routes={})
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/"api.h").write_text(header)
        (d/"test.c").write_text(c)
        for target,backend in ROUTES.items():
            asm,routes=build.assemble(ordinary,backend,target,4)
            if build.assemble(compact,backend,target,4)!=(asm,routes):
                raise ValueError(target+" assembly")
            direct=[k for k,v in routes.items() if v=="avx2"]
            if direct!=(["gain32","rank32","paint"] if target=="avx2" else []):
                raise ValueError(routes)
            (d/"lanes.s").write_text(asm)
            runner=build.runner(target)
            sp.run([build.compiler(target),"-O2","-std=c11",*(["-static"] if runner else []),
                    d/"test.c",d/"lanes.s","-o",d/"test"],check=True,timeout=60)
            calls=int(sp.check_output([*runner,d/"test"],input=stream,timeout=15))
            if calls!=len(ordinary)*len(SIZES)*BLOCKS:
                raise ValueError(calls)
            report["routes"][target]=dict(direct=direct,assembly=digest(asm),calls=calls)
    return report


if __name__=="__main__":
    src=(HERE/"lanes.rk").read_text()
    ordinary=(HERE/"lanes.rill").read_text()
    report=run(parse(ordinary),compile_source(src)[1])
    print(json.dumps(dict(compact=digest(src),ordinary=digest(ordinary),**report),indent=2))
