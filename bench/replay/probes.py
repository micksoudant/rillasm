"""Reviewers' separate expected values for vector primitives, forwarding and view lifetime."""
import json
from pathlib import Path
import random
import struct
import sys
import tempfile
import history

HERE=Path(__file__).resolve().parent


def vectors():
    r=random.Random(855)
    out=bytearray()
    data=bytearray()
    for n in range(1000):
        x,y,s=[(b'\x00\x80'*32 if n==0 else bytes([n]*64) if n<256 else r.randbytes(64)) for _ in range(3)]
        data+=x+y+s
        out+=bytes(x[t&63] for t in s)
        out+=bytes((x+y)[t&127] for t in s)
        for i,t in enumerate(s):
            z=int.from_bytes(y[i&~7:(i&~7)+8],'little')
            out.append(((z|(z<<64))>>(t&63))&255)
        for w in [1,2]:
            for j in range(0,64,2*w):
                z=sum(int.from_bytes(x[k:k+w],'little',signed=w==2)*int.from_bytes(y[k:k+w],'little',signed=True) for k in (j,j+w))
                if w==1:z=max(-32768,min(z,32767))
                out+=(z%(1<<(16*w))).to_bytes(2*w,'little')
        for test in [lambda i:x[i]>=128,lambda i:x[i]==128,lambda i:1<=x[i]<=254,lambda i:y[i]==255,lambda i:False]:
            out+=sum((1<<i) for i in range(64) if test(i)).to_bytes(8,'little')
        out+=bytes(((((a+b-c)&255)^(a&b))|c) for a,b,c in zip(x,y,s))
    return data,out


def records():
    data=random.Random(921).randbytes(100001)
    a=[[0,0,0] for i in range(256)]
    for v in data:
        i=v^13
        n,t,k=a[i]
        k=(k+1)%65536
        x=v|1
        n=(n+(x^19))%256
        t=(t+x-n*7777777-13-3)&0xffffffff
        k^=((t-(1<<32) if t>>31 else t)>>17)&0xffff
        a[i]=[n,t,k]
    oracle=b''.join(struct.pack("<BIH",*v) for v in a)
    return data,oracle


def reject(cli):
    import subprocess as sp
    failures={}
    base="""@record
class Cell:n:u8
def main():
 a=buffer(1)
 b=Cell(1)
 for z in records(9):
    c=Cell(1)
    w=slice(z,0,1)
    #X
 return 0
"""
    for stmt in ["a=z","a=w","a=z if True else a","a=slice(w,0,1)","b=c","b=span(c,0,1)","z=a","w=a","c=b","break\n print(w[0])","continue\n print(c[0].n)"]:
        src=base.replace("#X",stmt)
        p=sp.run([cli,"check","-","--json"],input=src.encode(),capture_output=True,timeout=10)
        if p.returncode!=1 or p.stdout:
            raise ValueError(stmt)
        error=json.loads(p.stderr)["error"]
        if error["code"] not in ("E_LIFETIME","E_SHADOW","E_UNKNOWN","E_ASSIGN"):
            raise ValueError((stmt,error))
        failures[stmt]=error["code"]
    return failures


def probe(package):
    cli=package/"rill"
    result=dict(version=history.run(cli,"--version").decode().strip(),failures=reject(cli),
                files={},routes={})
    for name in ("pipeline.rill","pipe.c","main.rill","cells.rill","vectors.rill"):
        result["files"][name]=history.sha((HERE/name).read_bytes())
    for name,src,fixture in (("vectors","vectors.rill",vectors),("records","main.rill",records)):
        data,want=fixture()
        row=result[name]=dict(input=history.sha(data),output=history.sha(want),bytes=len(want),passed=[])
        for target in history.ROUTES:
            actual=history.run(cli,"run",HERE/src,"--target",target,data=data)
            if actual!=want:
                raise ValueError((name,target))
            row["passed"].append(target)
    src=HERE/"pipeline.rill"
    history.run(cli,"header",src,"-o","pipeline.h")
    for route in [*history.ROUTES,"direct-1","direct-2","direct-4","direct-8","gcc-avx2"]:
        direct=route.startswith("direct-")
        target=route if route in history.ROUTES else "avx2"
        mode="direct" if direct else "gcc" if route=="gcc-avx2" else "auto"
        asm=history.run(cli,"asm",src,"--target",target,"--backend",mode,"--unroll",route[-1] if direct else "4")
        (history.HOME/"pipeline.s").write_bytes(asm)
        if history.link(target,HERE/"pipe.c","pipeline.s")!=b"ok\n":
            raise ValueError(route)
        result["routes"][route]=dict(assembly=history.sha(asm),pairs=4096,local=1)
    return result


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        history.HOME=Path(tmp)
        print(json.dumps(probe(Path(sys.argv[1]).resolve()),indent=2))
