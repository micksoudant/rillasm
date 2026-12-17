"""Recreate syntax packets or score independent submitted source without exposing the oracle."""
import ctypes as C
from pathlib import Path
import hashlib
import json
import random
import sys
import tempfile

here=Path(__file__).resolve().parent
repo=here.parents[1]
sys.path.insert(0,str(repo))
from agent.dense import parse,unpack
from agent.implicit import expand
import build

packs=["kernel","dense","positional","positional","dense","kernel","declared","declared"]
cards={
"kernel":"""Write one definition per line. Array arguments use single letters. Output o goes first on stores. Scalar k has annotation :u32. Examples
def dot(a,b):return sum(a*b)
def add(o,a,k:u32):store(o,a+k)
""",
"dense":"""Write one definition per line. List arguments separated by spaces. Output o goes first on stores. Scalar k has annotation :u32. Use = to sum, := to store. Examples
dot a b=a*b
add o a k:u32:=a+k
""",
"positional":"""Write one definition per line. Use = to sum, := to store. Arguments are inferred from used operands, in order (output o for stores, then consecutive arrays a,b,c,d, then scalar k if used). Examples
dot=a*b
add:=a+k
"""}
cards["declared"]="""Write one definition per line. Declare consecutive input arrays a to d and optional scalar k together in order after the space. Use = to sum, := to store (output o automatically first). Examples
dot ab=a*b
add ak:=a+k
"""
rules="""All operands are unsigned 32-bit lanes. Arithmetic wraps per operation. Shifts mask distances with 31. Use Python expression syntax and precedence with + - * ^ & | << >> and comparisons yielding 0 or 1. Conditional form x if a>b else y. No indexing, calls or comments inside expressions.
"""
brief="""Create answer.txt containing three definitions in order. Only use the provided card. No compiler calls.
1. fold(a,b) returns the wrapping sum of (a xor (a shifted right 11)) multiplied by b elementwise.
2. gate(o,a,b,k) stores b when a is greater than k, otherwise a xor b.
3. Edit the existing clamp definition below to store the larger of a and k. Preserve its exact argument order and ABI including the b input, even though its value no longer affects the result.
"""
starter=["def clamp(o,a,b,k:u32):store(o,a if b>k else k)","clamp o a b k:u32:=a if b>k else k","clamp:=a if b>k else k","clamp abk:=a if b>k else k"]
signature=[("fold",["a","b"]),("gate",["o","a","b","k"]),("clamp",["o","a","b","k"])]

def decode(mode,s):
    return {"kernel":lambda text:text,"dense":unpack,"positional":expand,"declared":lambda text:expand(text,declared=True)}[mode](s)

def evaluate(mode,text):
    U=C.c_uint32
    P=C.POINTER(U)
    funcs=parse(decode(mode,text))
    if list(funcs)!=[k for k,_ in signature]:
        raise ValueError("function order or names")
    for k,args in signature:
        fn=funcs[k]
        if (list(fn.args)!=args or not fn.kernel or fn.output!=("" if k=="fold" else "o") or
            any(t!=dict(o="Out:u32",k="u32").get(a,"In:u32") for a,t in fn.args.items())):
            raise ValueError(f"{k} ABI changed")
    hashes={}
    for target,backend in [("x86-64","gcc"),("avx2","direct")]:
        asm,_=build.assemble(funcs,backend,target,4)
        hashes[target]=hashlib.sha256(asm.encode()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"lib.so")
            build.gcc(["-shared","-x","assembler","-","-o",path],asm)
            lib=C.CDLL(path)
            dot=lib.rill_fold
            dot.argtypes,dot.restype=[P,P,C.c_uint64],U
            rng=random.Random(1371)
            for n in [*range(33),63,64,65,257]:
                a,b=[(U*n)(*(rng.getrandbits(32) for i in range(n))) for _ in range(2)]
                if dot(a,b,n)!=sum((x^(x>>11))*y for x,y in zip(a,b))&0xffffffff:
                    raise ValueError("fold mismatch")
                for k,fn,expected in [("gate",lib.rill_gate,lambda x,y,t:y if x>t else x^y),
                                      ("clamp",lib.rill_clamp,lambda x,y,t:max(x,t))]:
                    fn.argtypes,fn.restype=[P,P,P,U,C.c_uint64],None
                    for t in (0,1,2147483648,4294967295):
                        o=(U*(n+1))()
                        o[n]=0x1234
                        fn(o,a,b,t,n)
                        if list(o)!=[expected(x,y,t) for x,y in zip(a,b)]+[0x1234]:
                            raise ValueError(k+" mismatch")
    return hashes

def packet(i):
    mode=packs[i]
    return cards[mode]+rules+brief+starter[list(cards).index(mode)]+"\n"

if __name__=="__main__":
    action=sys.argv[1]
    if action=="prepare":
        root=Path(sys.argv[2])
        for i in range(len(packs)):
            d=root/str(i)
            d.mkdir(parents=True)
            (d/"card.txt").write_text(packet(i))
            print(hashlib.sha256(packet(i).encode()).hexdigest())
    else:
        stored=json.loads((here/"answers.json").read_text()) if action=="replay" else None
        rows=[]
        for i,mode in enumerate(packs):
            text=stored[i]["source"] if stored else (Path(sys.argv[2])/str(i)/"answer.txt").read_text()
            row=dict(mode=mode,source=text,packet=packet(i))
            try:
                row["assembly"]=evaluate(mode,text)
            except Exception as e:
                row["failure"]=str(e)
            rows.append(row)
        if stored and stored!=rows: raise ValueError("trial replay drift")
        print(json.dumps(rows,indent=2))
