"""Frozen edit task, language cards, callers and independent expected bytes."""
from functools import lru_cache
import hashlib
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from agent.dense import unpack,pack
sys.path.insert(0,str(ROOT/"bench/ten"))
from spec import types,signature
sys.path.remove(str(ROOT/"bench/ten"))

MODES=("plain","ascii","han","rust","go")
RILL=MODES[:3]
DENSE=MODES[1:3]
ASSIGN={f"{i+1}{chr(97+j)}":mode for i in range(3) for j,mode in enumerate(MODES)}
LIMIT=8


def digest(b):
    return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()


def head(mode):
    return signature(mode,10)+(":" if mode=="plain" else "{")


def caller(mode,source):
    if not source.startswith(head(mode)):
        raise ValueError("Restore the exact function header.")
    if mode in DENSE:
        source=unpack(source,mode)
    body=source.rstrip()+"\n"
    if mode=="rust":
        return "main.rs","use std::io::{Read,Write};\n"+types(mode,10)+body+"""const _:fn(&mut [Sample],&[Flag])=solve;
fn main(){
 let mut b=Vec::new();
 std::io::stdin().read_to_end(&mut b).unwrap();
 let mut a=Vec::with_capacity(b.len()/3);
 let mut f=Vec::with_capacity(b.len()/3);
 for v in b.chunks_exact(3){
  a.push(Sample{value:v[0]});
  f.push(Flag{tag:v[1],weight:v[2]});
 }
 solve(&mut a,&f);
 for (i,p) in b.chunks_exact_mut(3).enumerate(){
  p[0]=a[i].value;p[1]=f[i].tag;p[2]=f[i].weight;
 }
 std::io::stdout().write_all(&b).unwrap();
}
"""
    if mode=="go":
        return "main.go",'package main\nimport("io";"os")\n'+types(mode,10)+body+"""var _ func([]Sample,[]Flag)=solve
func main(){
 b,_:=io.ReadAll(os.Stdin)
 n:=len(b)/3
 a:=make([]Sample,n)
 f:=make([]Flag,n)
 for i:=range a{
  a[i]=Sample{b[3*i]}
  f[i]=Flag{b[3*i+1],b[3*i+2]}
 }
 solve(a,f)
 for i:=range a{b[3*i],b[3*i+1],b[3*i+2]=a[i].value,f[i].tag,f[i].weight}
 os.Stdout.Write(b)
}
"""
    return "main.rill",types(mode,10)+body+"""def main():
 b=slurp()
 n=len(b)//3
 a=Sample(n)
 f=Flag(n)
 for i in range(n):
  a[i].value=b[3*i]
  f[i].tag=b[3*i+1]
  f[i].weight=b[3*i+2]
 solve(a,f)
 for i in range(n):
  b[3*i]=a[i].value
  b[3*i+1]=f[i].tag
  b[3*i+2]=f[i].weight
 write(b)
 return 0
"""


@lru_cache(None)
def control(mode,stage):
    if mode=="go":
        bodies=["for i:=range a{t:=uint64(a[i].value)*uint64(f[i].weight)+uint64(f[i].tag);if t>255{t=255};a[i].value=byte(t)}",
                "var c uint64;for i:=range a{x:=f[i];if x.tag&128!=0{c=0};t:=uint64(a[i].value)*uint64(x.weight)+uint64(x.tag&127)+c;c=t%128;t/=128;if t>255{t=255;c=0};a[i].value=byte(t)}"]
        out=head(mode)+bodies[stage==2]+"}\n"
        return out if stage else out.replace("byte(t)","t")
    if mode=="rust":
        bodies=["for i in 0..a.len(){let mut t=a[i].value as u64*f[i].weight as u64+f[i].tag as u64;if t>255{t=255}a[i].value=t as u8;}",
                "let mut c=0;for i in 0..a.len(){let x=&f[i];if x.tag&128!=0{c=0}let mut t=a[i].value as u64*x.weight as u64+(x.tag&127)as u64+c;c=t%128;t/=128;if t>255{t=255;c=0}a[i].value=t as u8;}"]
        out=head(mode)+bodies[stage==2]+"}\n"
        return out if stage else out.replace("t as u8;","t;")
    bodies=["""
 for i in range(len(a)):
  t=u64(a[i].value)*u64(f[i].weight)+u64(f[i].tag)
  if t>255:t=255
  a[i].value=u8(t)
""","""
 c=0
 for i in range(len(a)):
  if f[i].tag&128:c=0
  t=u64(a[i].value)*u64(f[i].weight)+u64(f[i].tag&127)+c
  c=t%128
  t//=128
  if t>255:
   t=255
   c=0
  a[i].value=u8(t)
"""]
    out=head("plain")+bodies[stage==2]
    if mode in DENSE:
        out=pack(types(mode,10)+out,mode)
        out=out[out.index("def solve"):]
    return out if stage else out.replace("u8(t)","t")


def oracle(stage,data):
    if len(data)%3 or stage not in (1,2):
        raise ValueError("bad fixture")
    result=bytearray(data)
    remainder=0
    for i in range(0,len(data),3):
        value,tag,weight=data[i:i+3]
        if stage==1:
            y=value*weight+tag
        else:
            bias=tag%128
            q=value*weight+bias+(remainder if tag<128 else 0)
            y,remainder=divmod(q,128)
            if q>=32768:
                remainder=0
        result[i]=min(y,255)
    return bytes(result)


@lru_cache(None)
def cases(stage,group):
    rng=random.Random(632930)
    if group=="public":
        data=[bytes([2,1,7,255,255,255,1,127,0,1,0,1]),b"",bytes([0,127,0,1,128,1,3,7,254])]
    elif group=="hidden":
        data=[bytes([255,127,128,0,1,0]),bytes([255,255,129,0,127,0]),
              bytes([255,128,128,0,127,0,0,1,0]),bytes([0,127,0,1,0,1,0,255,0,1,128,1]),
              bytes([3,5,20,3,69,20,3,4,0,3,5,21])*7,
              bytes([255,0,1,255,1,1,254,1,1,1,255,0,0,0,0]),
              bytes([0,127,255])*1025,bytes([255,255,255])*32]
        data.extend(rng.randbytes(3*n) for n in (1,2,7,15,16,17,31,32,33,63,64,65,257,4097,65536))
        data.append(bytes(x for a in range(256) for b in range(256) for x in (a,(a+b)&255,b)))
    elif group=="speed":
        data=[random.Random(800933).randbytes(3*1048576)]
    else:
        raise ValueError(group)
    return [(v,oracle(stage,v)) for v in data]


GUIDE="""Repair solve in place. Keep its header exactly and use the given records. a and f are distinct equal-length arrays, possibly empty. Each input triple is a[i].value, f[i].tag, f[i].weight (all bytes). Update only values. No I/O, unsafe code, extra functions, imports, shortcuts or hardcoding. The fixed caller outputs all triples. Aim for correct, fast code and few edit tokens.
Stage 1. Restore the build. Each new value is min(255, original value * weight + tag), computed without overflow.
"""
CHANGE="""Stage 2. New fixed-point format replaces stage 1. Process left to right with carry initially 0. If the high bit of tag is set, reset carry before this sample. Compute t = original value * weight + (tag & 127) + carry without overflow. Write min(255, floor(t/128)). Carry t mod 128 to the next sample, except clear it when the quotient EXCEEDS 255. Exactly 255 keeps the remainder. Same signature and constraints.
"""


def packet(mode):
    if mode=="rust":
        card="Rust 2021, rustc -O. Use as u8 for narrowing."
    elif mode=="go":
        card="Go, go build. Use byte(x) for narrowing."
    else:
        card="RillASM. First assignment declares per block. Fixed widths wrap, no implicit widening. Untyped integers default u64, literals take context. Use // % & and u8(x) for narrowing. "
        if mode=="plain":
            card+="Python-style indentation. Use if x: with else:, u64(x)."
        else:
            h,e,u=("?",":","U") if mode=="ascii" else ("如","别","无")
            card+=f"Separate statements by ; (optional after }}). Use {h}x{{...}}{e}{{...}}, {u}(x) for u64. Diagnostics locate the expanded file."
    rec=types(mode,10)
    if mode in DENSE:
        rec=pack(rec,mode)
    return GUIDE+card+"\nProvided types\n"+rec.rstrip()+"\nCurrent function\n"+control(mode,0)
