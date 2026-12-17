"""Generate nested u32 expressions and compare two coinciding inputs with a scalar AST oracle."""
import ctypes as C
import json
from pathlib import Path
import random
import sys
import tempfile

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"skills/rillasm/scripts"))
import build
from language import parse
import tune

ops=['+','-','*','>>','<<','<','==','>','!=','<=','>=','|','&','^']
lengths=[0,1,2,3,4,5,7,8,9,13,16,19,21,32,63,64,65,112,175]


def expression(rng,depth):
    if not depth or rng.randrange(3)==0:
        return rng.choice(["a","b","k","g","0","1","2","4294967295","2147483648","31"])
    if rng.randrange(4)==0:
        x,y,c,d=[expression(rng,depth-1) for i in range(4)]
        return f"({x} if {c}{rng.choice(ops[5:11])}{d} else {y})"
    return f"({expression(rng,depth-1)}{rng.choice(ops)}{expression(rng,depth-1)})"


def check(directory,seed):
    if not build.cpu_avx2(): raise SystemExit("Requires AVX2")
    rng=random.Random(seed)
    report={w:{"gcc":0,"avx2":0} for w in (0,1,2,4,8)}
    for j in range(10):
        src=""
        for i in range(50):
            e=expression(rng,4)
            src+=f"def store{i}(k:u32,a,o,g:u32,b):store(o,{e})\ndef s{i}(g:u32,a,k:u32,b):return sum({e})\n"
        funcs=parse(src)
        for width,counts in report.items():
            asm,routes=build.assemble(funcs,'auto' if width else 'gcc','avx2',width or 1)
            path=str(directory/f"lib{j}-{width}.so")
            build.gcc(["-shared","-x","assembler","-","-o",path],tune.tag_symbols(asm,"test"))
            lib=C.CDLL(path)
            for key,f in funcs.items():
                run=getattr(lib,'test_'+f.symbol)
                run.argtypes=[tune.P if ":" in t else tune.U for t in f.args.values()]+[tune.N]
                run.restype=None if f.output else tune.U
                for n in lengths:
                    args,keep=tune.inputs(f,n,n)
                    args['b']=args['a']
                    expected=[tune.oracle(f.tree,{k:(v[i] if isinstance(v,tune.P) else v)
                                               for k,v in args.items()}) for i in range(n)]
                    got=run(*args.values(),n)
                    if f.output:
                        dst=args['o']
                        ok=dst[:n]==expected and dst[n]==dst[-1]==0xdeadbeef
                    else:
                        ok=got==sum(expected)&0xffffffff
                    if not ok: raise ValueError((n,f.symbol,src.splitlines()[f.node.lineno-1],width))
                    counts[routes[key]]+=1
    return dict(seed=seed,lengths=lengths,expressions=500,calls=report)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(check(Path(tmp),301),indent=2))
