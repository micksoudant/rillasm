"""Replay with python3 -B bench/widen/predicates.py from the checkout root.

Requires Linux x86-64, GCC and an executable temporary directory. Compile all
six byte comparisons directly in both operand orders, plus x>>7 via auto.
Link the kernels once and compare native results to Python prefix sums over
a permutation of all 256 bytes. Lengths include zero and all SSE2 tails.
"""
import ctypes as ct
from itertools import accumulate
import operator
from pathlib import Path
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"compiler"))
from core import parse
from emit import compile_assembly

OPS = {"==":operator.eq, "!=":operator.ne, "<":operator.lt, "<=":operator.le,
       ">":operator.gt, ">=":operator.ge}
BOUNDS = (*range(258),2**64-1)
LENGTHS = (*range(34),255,256,257,493,514,545)
DATA = bytes((71*i+137)%256 for i in range(max(LENGTHS)))


def cases():
    # Put any GCC output before the direct emitter switches to Intel syntax.
    yield "x>>7","auto",lambda x:x//128
    for symbol,test in OPS.items():
        for k in BOUNDS:
            yield f"x{symbol}{k}","direct",lambda x,t=test,k=k:t(x,k)
            yield f"{k}{symbol}x","direct",lambda x,t=test,k=k:t(k,x)


def check(folder):
    parts = []
    tests = []
    for i,(expr,backend,oracle) in enumerate(cases()):
        asm,direct = compile_assembly(parse("u64="+expr),"x86-64",backend,4)
        if backend=="auto":
            print(expr,"direct" if direct else "gcc")
        elif not direct:
            raise ValueError(f"Expected direct emission for {expr}")
        # Keep one stack note. GCC and the direct backend use different section types.
        if i:
            asm = asm.removesuffix('.section .note.GNU-stack,"",@progbits\n')
        # Each stream exports rill_main. Give every copy private symbols and labels.
        name = f"case_{i}"
        parts.append(asm.replace("rill_main",name).replace(".L",f".L{name}_"))
        tests.append((name,expr,oracle))
    library = folder/"predicates.so"
    sp.run(["gcc","-pipe","-shared","-x","assembler","-","-o",library],
           input="\n".join(parts),text=True,check=True)
    lib = ct.CDLL(str(library))
    for name,expr,oracle in tests:
        fn = getattr(lib,name)
        fn.argtypes = [ct.c_char_p,ct.c_uint64]
        fn.restype = ct.c_uint64
        expected = list(accumulate(map(oracle,DATA),initial=0))
        for n in LENGTHS:
            actual = fn(DATA,n)
            if actual!=expected[n]:
                raise ValueError((expr,n,actual,expected[n]))
    print(len(tests),"kernels,",len(LENGTHS),"lengths,",len(tests)*len(LENGTHS),"calls passed")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp).resolve())
