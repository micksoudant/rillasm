"""Grade saved answers using the archived compiler and small experimental adapters."""
import ctypes as ct
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASE="ecdd144d8a1227a1bd74e6c931a68fea5ac8f06d"
sys.path.insert(0,str(ROOT/"bench/peers"))
from compare import tokens

# Reference signatures use only established syntax. Expected values are computed separately.
REF={
    "a":["sq(x):u16->u64=x*x","inv(!o,t):u8:=255-t","hits($k,a):u8->u32=a>=k",
         "plus(!o,b,a):u64:=a+b","u64=x*x"],
    "b":["bias(!o,x,$k):u16:=k","gap(b,a):u8->u64=b-a","pairs(y,x):u32->u64=x*y",
         "reduce(data,$m,!result):u16:=data%7",":=x&127"],
    "c":["area(y,x):u8->u32=x*y","flip(!o,a):u16:=a^3","above(b,$k):u16->u64=b>k",
         "sub(!o,b,a):u32:=a-b","u64=x<37"],
    "d":["pick(!o,y,x):u64:=x","delta(a,b):u8->u64=a-b","power(y):u32->u64=y*y",
         "adjust(src,!dst,$amount):u16:=src+amount",":=x%10"]}
ORACLE={
    "a":[lambda x:x*x, lambda x:255-x,lambda k,a:int(a>=k),lambda b,a:a+b],
    "b":[lambda x,k:k, lambda b,a:b-a,lambda y,x:x*y,lambda data,m:data%7],
    "c":[lambda y,x:x*y,lambda a:a^3,lambda b,k:int(b>k),lambda b,a:a-b],
    "d":[lambda y,x:x,lambda a,b:a-b,lambda y:y*y,lambda x,k:x+k]}
ORDER=["base split packed base split packed".split(),"packed split base packed split base".split(),
       "group short base group short base".split(),"base short group base short group".split()]
WIDTHS=("8","16","32","64")


def expand(src,arm):
    """Expand only the frozen grouped alternatives. The baseline rejects all other changes."""
    if arm=="uniform":
        named=re.fullmatch(r"\s*(\w+\([^()]*\))(8|16|32|64)(?:/(8|16|32|64))?([:=].*)",src,re.ASCII)
        if named:
            head,width,wider,rest=named.groups()
            return head+":u"+width+("->u"+wider if wider else "")+rest
        arm="group"
    if arm not in ("packed","split","group"):
        return src
    match=re.fullmatch(r"\s*([A-Za-z_]\w*)[ \t]+([a-z]+)([0-9/]+)[ \t]*(:=|=)(.*)",src,re.ASCII)
    if not match:
        return src
    name,letters,digits,op,body=match.groups()
    if "o" in letters or "k"==letters or len(set(letters))!=len(letters):
        raise ValueError("grouped parameters")
    widths={x:"u"+x for x in WIDTHS}
    sep="" if arm=="packed" else "/"
    if op=="=":
        widths.update({x+sep+y:"u"+x+"->u"+y for i,x in enumerate(WIDTHS) for y in WIDTHS[i+1:]})
    if digits not in widths:
        raise ValueError("width suffix")
    args=["!o"] if op==":=" else []
    args+=["$k" if a=="k" else a for a in letters]
    return f"{name}({','.join(args)}):{widths[digits]}{op}{body}"


def library(fn,asm,oracle,folder):
    so=folder/"test.so"
    sp.run(["gcc","-shared","-x","assembler","-","-o",so],text=True,input=asm,check=True)
    f=getattr(ct.CDLL(str(so)),fn.symbol)
    typ=getattr(ct,"c_uint"+fn.width[1:])
    ret=getattr(ct,"c_uint"+fn.lane.width[1:])
    f.restype=None if fn.output else ret
    f.argtypes=[typ if p.role=="scalar" else ct.POINTER(typ) for p in fn.params]+[ct.c_uint64]
    mask=typ(-1).value
    for scalar in (0,1,37,mask):
        arrays=[]
        out=(typ*258)(*([91]*258))
        for i,p in enumerate(fn.params):
            data=[0,1,mask,37,mask-1]+[(j+1)*(i*53+7) for j in range(252)]
            arrays.append(out if p.role=="out" else scalar if p.role=="scalar" else
                          (typ*257)(*(data[i:]+data[:i])))
        values=[oracle(*(v if p.role=="scalar" else v[j] for p,v in zip(fn.params,arrays)
                         if p.role!="out")) for j in range(257)]
        for n in (0,1,7,16,31,32,257):
            value=f(*arrays,n)
            if fn.output:
                if out[:n]!=[v&mask for v in values[:n]] or out[n]!=91:
                    return False
            elif value!=ret(sum(values[:n])).value:
                return False
    return True


def stream(rill,src,brief,d):
    app=d/"app"
    sp.run([rill,"build","-","-o",app],text=True,input=src,check=True)
    for data in (b"",bytes(range(256))*257+b"\x24\x25\xff"):
        expected={"a":f"{sum(x*x for x in data)}\n".encode(),
                  "b":bytes(x%128 for x in data),"c":f"{sum(x<37 for x in data)}\n".encode(),
                  "d":bytes(x%10 for x in data),
                  "f":f"{sum(data)}\n".encode(),"g":bytes(x//3 for x in data),
                  "h":f"{data.count(0)}\n".encode(),"i":bytes(x^17 for x in data)}[brief]
        if sp.check_output([app],input=data,timeout=10)!=expected:
            return False
    return True


def grade(src,arm,brief,d):
    from core import parse,Error
    from emit import assemble
    if not isinstance(src,str) or len(src.splitlines())!=len(REF[brief]):
        return ["packet"]*len(REF[brief])
    results=[]
    for j,(line,ref) in enumerate(zip(src.splitlines(),REF[brief])):
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            expected=parse(ref)[0]
            try:
                fn=parse(expand(line,arm))[0]
            except (Error,ValueError):
                results.append("syntax")
                continue
            if (fn.name,fn.signature)!=(expected.name,expected.signature):
                results.append("ABI")
                continue
            asm=assemble([fn],"x86-64","auto",4)
            ok=(stream(d/"rill",line,brief,Path(tmp)) if j==4 else
                library(fn,asm,ORACLE[brief][j],Path(tmp)))
            if fn==expected and asm!=assemble([expected],"x86-64","auto",4):
                raise ValueError("Unexpected assembly mismatch")
            results.append("pass" if ok else "output")
    return results


def run(d,follow):
    archive=sp.check_output(["git","archive",BASE,"rill","compiler"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    sys.path.insert(0,str(d/"compiler"))
    directory=HERE/"followup" if follow else HERE
    prefix=(directory/"pre.txt").read_text() if follow else ""
    answers=json.loads((directory/"answers.json").read_text())
    rows,parts={},{}
    for index in range(6 if follow else 12):
        slot=f"{index+1:02}"
        task=index//6+2*follow
        brief="abcd"[task]
        arm=ORDER[task][index%6]
        model="astra" if (index+index//6+follow)%2==0 else "sol"
        src=answers[slot]
        guide=((HERE if arm=="base" else directory)/(arm+".md")).read_text()
        parts[slot+"g"]=guide
        parts[slot+"p"]=prefix+guide+(directory/(brief+".txt")).read_text()
        parts[slot+"r"]=src if isinstance(src,str) else ""
        rows[slot]=dict(brief=brief,model=model,arm=arm,results=grade(src,arm,brief,d))
    totals={}
    for enc,counts in tokens(parts).items():
        for slot,row in rows.items():
            reply=answers[slot]
            cost=counts[slot+"r"] if isinstance(reply,str) else reply[enc]
            prompt=counts[slot+"p"]
            row[enc]=dict(skill=counts[slot+"g"],prompt=prompt,reply=cost)
            t=totals.setdefault(row["model"]+"-"+row["arm"],dict(correct=0))
            t[enc]=t.get(enc,0)+prompt+cost
            if enc=="o200k_base":
                t["correct"]+=row["results"].count("pass")
    return dict(rows=rows,totals=totals)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve(),"--follow" in sys.argv),indent=2))
