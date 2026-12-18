"""Fresh Linux application trials. Check public functions with independent Python arithmetic."""
import ctypes as c
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile

U8,U16,U32,U64,I = c.c_uint8,c.c_uint16,c.c_uint32,c.c_uint64,c.c_int32


def cases(task,dll):
    def fn(name,result,*args):
        f=getattr(dll,name)
        f.argtypes=args
        f.restype=result
        return f
    rng=random.Random(63211)
    if task=="flags":
        flag=fn("flag",I,U32)
        below=fn("below",I,I,U32)
        field=fn("field",U64,U8)
        for w in [*range(256),2**31,2**32-1]:
            yield "flag",(w,),int(bool(w&4)),flag(w)
            for x in (-2**31,-1,0,1,255,2**31-1):
                yield "below",(x,w),int(x<w),below(x,w)
        for x in range(256):
            yield "field",(x,),x<<40,field(x)
    elif task=="span":
        f=fn("range2",U64,c.POINTER(I),I)
        edges=[[],[-1],[0,0],[-2147483648,2147483647],[-2147483648,0],[2147483647,-1,0]]
        for xs in edges+[[rng.randrange(-2**31,2**31) for _ in range(n)] for n in range(2,101)]:
            data=(I*len(xs))(*xs)
            yield "range2",(len(xs),),(max(xs)-min(xs))**2 if xs else 0,f(data,len(xs))
            yield "unchanged",(len(xs),),True,list(data)==xs
    elif task=="product":
        cost=fn("cost",U64,U16,U16)
        gain=fn("gain",I,U16,U16)
        carry=fn("carry",I,U8,U8)
        rolled=fn("rolled",I,U8,U8)
        for a in range(256):
            for b in range(256):
                yield "carry", (a,b),int(a+b>255),carry(a,b)
                yield "rolled",(a,b),int((a+b)%256<4),rolled(a,b)
        edges=[0,1,32767,32768,46340,46341,65534,65535]
        for a in edges:
            for b in edges:
                yield "cost",(a,b),a*b,cost(a,b)
                yield "gain",(a,b),a-b,gain(a,b)
    elif task=="energy":
        energy=fn("energy",U64,c.POINTER(U16),I)
        jumps=fn("jumps",I,c.POINTER(U16),I)
        seqs=[[],[0],[65535],[299,0,300,0,301,0],[65535]*1000,[0,65535]*500]
        for xs in seqs+[[rng.randrange(65536) for _ in range(n)] for n in range(2,101)]:
            data=(U16*len(xs))(*xs)
            yield "energy",(len(xs),),sum(x*x for x in xs),energy(data,len(xs))
            yield "unchanged",(len(xs),),True,list(data)==xs
            yield "jumps",(len(xs),),sum(x-y>=300 for x,y in zip(xs,xs[1:])),jumps(data,len(xs))
            yield "unchanged",(len(xs),),True,list(data)==xs
    else:
        clear=fn("clear",None)
        add=fn("add",None,I,U32,U32)
        lookup=fn("lookup",U64,I)
        tags=[0,-1,2,-2147483648,2147483647,-5,9,512]
        for i in range(24):
            clear()
            ref={}
            rng.shuffle(tags)
            for tag in tags:
                yield "empty",(tag,),0,lookup(tag)
            for j,tag in enumerate(tags+tags):
                a,b=(2**32-1,2**32-1) if j==0 else (rng.getrandbits(32),rng.getrandbits(32))
                ref[tag]=a*b
                add(tag,a,b)
                for k in tags+[555]:
                    yield "lookup",(k,),ref.get(k,0),lookup(k)


def check(rill,task,source,mode=()):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        (path/"answer.ra").write_text(source)
        result=sp.run([rill,"app","answer.ra","--emit","obj","-o","run.o","--json",*mode],
                      cwd=d,text=True,capture_output=True,timeout=10)
        if result.returncode:
            return result.stderr.strip()[:420]
        sp.run(["gcc","-shared","-Wl,-Bsymbolic","run.o","-o","answer.so"],cwd=d,check=True)
        try:
            for name,args,want,got in cases(task,c.CDLL(str(path/"answer.so"))):
                if want!=got:
                    return f"{name}{args} expected {want} got {got}"
        except AttributeError as ex:
            return "Missing export "+str(ex).split()[-1]
    return "PASS"


if __name__=="__main__":
    print(check(Path(sys.argv[1]).resolve(),sys.argv[2],sys.stdin.read()))
