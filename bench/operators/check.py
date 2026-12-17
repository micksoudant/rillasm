"""RillASM 2.0 integer operator matrix. Generate expected bytes independently."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import itertools
import json
import operator
from pathlib import Path
import random
import struct
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"compiler"))
from core import Error, parse
import emit
import shutil

MASK = 2**32-1
TESTS = {"==":operator.eq, "!=":operator.ne, "<":operator.lt, "<=":operator.le,
         ">":operator.gt, ">=":operator.ge}
OPS = {**TESTS, "|":operator.or_, "^":operator.xor, "&":operator.and_,
       "<<":lambda a,b:a<<(b%32), ">>":lambda a,b:a>>(b%32),
       "+":operator.add, "-":operator.sub, "*":operator.mul}
# Independent description of the documented grammar, weak to strong.
POWER = {op:i for i,group in enumerate((TESTS, "|", "^", "&", ("<<",">>"), "+-", "*"))
         for op in group}
EDGES = [0,1,2,7,15,16,30,31,32,33,63,64,255,65535,65536,2**31-1,2**31,MASK-1,MASK]
LENGTHS = [0,1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65]
ROUTES = {"baseline":("gcc","x86-64"),"direct":("direct","avx2"),"arm":("gcc","aarch64")}


def cases():
    # Keep exactly the parentheses necessary for binary pairs.
    for a,b in itertools.product(OPS,repeat=2):
        chained = a in TESTS and b in TESTS
        plain = f"x{a}y{b}k"
        left = plain if POWER[a]>=POWER[b] and not chained else f"(x{a}y){b}k"
        right = plain if POWER[a]<POWER[b] else f"x{a}(y{b}k)"
        yield left,(b,(a,"x","y"),"k")
        yield right,(a,"x",(b,"y","k"))
    # Select on each comparison, with a binary operator at each branch,
    # inside each comparison operand and outside a select on either side.
    for test in TESTS:
        yield f"x{test}y?k:x",("?",(test,"x","y"),"k","x")
    cond = ("<","x","k")
    select = ("?",cond,"y","k")
    for op in OPS:
        inner = (op,"x","y")
        yield f"x<k?x{op}y:k",("?",cond,inner,"k")
        yield f"x<k?k:x{op}y",("?",cond,"k",inner)
        yield f"(x{op}y)<k?x:y",("?",("<",inner,"k"),"x","y")
        yield f"k<(x{op}y)?x:y",("?",("<","k",inner),"x","y")
        yield f"(x<k?y:k){op}x",(op,select,"x")
        yield f"x{op}(x<k?y:k)",(op,"x",select)
    yield "y==x?x<k?y:k:x",("?",("==","y","x"),select,"x")
    yield "y==x?x:x<k?y:k",("?",("==","y","x"),"x",select)


def lane(t,values):
    if isinstance(t,str):
        return values[t]
    if t[0]=="?":
        return lane(t[2] if lane(t[1],values) else t[3],values)
    return OPS[t[0]](lane(t[1],values),lane(t[2],values)) & MASK


def oracle(rows):
    rng = random.Random(4809)
    n = max(LENGTHS)
    xs = EDGES+EDGES
    ys = EDGES+EDGES[::-1]
    xs += [rng.getrandbits(32) for _ in range(n-len(xs))]
    ys += [rng.getrandbits(32) for _ in range(n-len(ys))]
    def words(v):
        return struct.pack(f"<{len(v)}I",*v)
    data = bytearray(words(xs+ys+EDGES+LENGTHS))
    for _,t in rows:
        for k in EDGES:
            values = [lane(t,dict(x=x,y=y,k=k)) for x,y in zip(xs,ys)]
            data += words(values+[sum(values[:n]) & MASK for n in LENGTHS])
    return data


def caller(size):
    template = (Path(__file__).with_name("caller.c")).read_text()
    table = ",\n".join(f"    {{rill_m{i},rill_s{i}}}" for i in range(size))
    return (template.replace("/*TABLE*/",table).replace("/*N*/",str(max(LENGTHS)))
            .replace("/*K*/",str(len(EDGES))).replace("/*L*/",str(len(LENGTHS))))


def digest(text):
    return sha256(text.encode()).hexdigest()


def check():
    rows = list(cases())
    compact = "".join(f"m{i} ykx:={expr}\ns{i} ykx={expr}\n" for i,(expr,_) in enumerate(rows))
    new = parse(compact)
    header = emit.header(new)
    for a,b in itertools.product(TESTS,repeat=2):
        src = f"bad ykx=x{a}y{b}k"
        try:
            parse(src)
        except Error as err:
            if err.code!="E_EXPR":
                raise
        else:
            raise ValueError(src)
    inputs = oracle(rows)
    program = caller(len(rows))
    total = 2*len(rows)*len(EDGES)*len(LENGTHS)

    def verify(tag):
        backend,target = ROUTES[tag]
        asm = emit.assemble(new,target,backend,4)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/"api.h").write_text(header)
            (d/"main.c").write_text(program)
            (d/"library.s").write_text(asm)
            cc = emit.cc(target)
            runner = [shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if tag=="arm" else []
            sp.run([cc,"-O2",*(["-static"] if runner else []),d/"main.c",d/"library.s","-o",d/"main"],
                   timeout=120,check=True)
            out = sp.check_output([*runner,d/"main"],input=inputs,timeout=60)
            if int(out)!=total:
                raise ValueError((tag,out,total))
            return dict(assembly=digest(asm),calls=total,cc=sp.check_output(
                [cc,"-dumpfullversion"],text=True).strip())

    with ThreadPoolExecutor(max_workers=3) as pool:
        routes = dict(zip(ROUTES,pool.map(verify,ROUTES)))
    return dict(binary_pairs=2*len(OPS)**2,selects=len(rows)-2*len(OPS)**2,
                rejected_chains=len(TESTS)**2,kernels=len(new),lengths=LENGTHS,thresholds=EDGES,
                compact=digest(compact),header=digest(header),
                caller=digest(program),oracle=sha256(inputs).hexdigest(),routes=routes)


if __name__=="__main__":
    print(json.dumps(check(),indent=2))
