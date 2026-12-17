"""One semantics, independently checked through each lowering and representation."""
import ctypes as C
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from agent.dense import parse,pack,unpack,Error
from agent.implicit import expand
import build
from tune import tag_symbols,verify


class Lanes(unittest.TestCase):
    def test_equivalent(self):
        src="def shift(o,a,k:u32):store(o,a>>k)\ndef hits(a,b):return sum(a>b)"
        forms=[expand("shift:=a>>k\nhits=a>b")]
        for mode in ("ascii","han"):
            forms.append(unpack(pack(src,mode),mode))
        for target in ("avx2","portable","x86-64"):
            asm=lambda s:build.assemble(parse(s),"auto",target,4)[0]
            for f in forms:
                self.assertEqual(asm(src),asm(f))
        for invalid in ("x:=a+c","x=b","x:=k","x:=a+o","x:=a;return 0","x:=a+K","xx:=a\u2028yy=b+a"):
            with self.assertRaises((ValueError,SyntaxError,Error)): expand(invalid)

    def test_abi_preserving_edit(self):
        before="def clamp(o,a,b,k:u32):store(o,a if a>k else k)"
        after=expand("clamp:=a+(b&0) if a>k else k")
        edited=expand("clamp abk:=a if a>k else k",declared=True)
        self.assertEqual(build.header(parse(before)),build.header(parse(edited)))
        for src in ("m a:=a+b","m ac:=a","m aa:=a","m ka:=a+k","m:=a+k"):
            with self.assertRaises(ValueError): expand(src,declared=True)
        for t in ("x86-64","avx2"):
            self.assertEqual(build.assemble(parse(before),"auto",t,4),build.assemble(parse(after),"auto",t,4))
        with self.assertRaises(Error):
            parse("def m(o,a):store(o,a+(missing&0))")

    def test_unroll_guard(self):
        for width in (0,-1,True,3,16):
            with self.assertRaises(Error):
                build.assemble(parse("def ss(a): return sum(a)"),"auto","avx2",width)

    def test_lane_context(self):
        src="""def ones(a):return sum(a+((1<<32)==1))
def main():
 a:Buf[u32]=zeros(12)
 print(ones(a))
 print((1<<32)==1)
 return 0
"""
        self.assertEqual(sp.check_output([ROOT/"rill","run","-"],input=src.encode()),b"12\n0\n")

    def test_invalid(self):
        for invalid in ("def a(o,b):store(o,b>>o)", "def a(x):return sum(x>1>0)",
                        "def a(x):return sum(x if x else 1)",
                        "@kernel\ndef a(x:In[f32])->f32:return sum(x>>1)",
                        "def main(): K=1; K+=1; return u32(K)",
                        "def F()->u64:return 7\nF=1\ndef main():return 0"):
            with self.assertRaises(Error): parse(invalid)
        for src in (r"{=1\; +2}","{=(1; +2)}"):
            with self.assertRaises(ValueError): unpack(src)
        self.assertEqual(pack("@record\nclass Pair: n:u64"),"class Pair{n:u64}\n")
        for bad in ["class U{n:u64}","class\tS{n:u64}","{class Pair{n:u64}}"]:
            with self.assertRaises(ValueError): unpack(bad)
        with self.assertRaises(ValueError): pack("@record\nclass U: n:u64")

    def test_unsigned_widths(self):
        for t,bits in [("u8",8),("u16",16),("u32",32),("u64",64)]:
            s=f"""@kernel
def m(out:Out[{t}],a:In[{t}])->void: store(out,(a<<1)|(a>>{bits-1}))
def main():
 x:Buf[{t}]=zeros(1)
 y:Buf[{t}]=zeros(1)
 x[0]={2**(bits-1)+1}
 m(y,x)
 print(y[0])
 return 0
"""
            self.assertEqual(sp.check_output([ROOT/"rill","run","-"],input=s.encode()),b"3\n")

    def test_high_product(self):
        src="def high(a,b)->u64:return mulhi(a,b)"
        rng=random.Random(44)
        edge=[0,1,2**32-1,2**32,2**63,2**64-1]
        cases=[(a,b) for a in edge for b in edge]
        cases.extend((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(12000))
        with tempfile.TemporaryDirectory() as d:
            for i,flags in enumerate([[],["-U__SIZEOF_INT128__"]]):
                path=Path(d)/f"high{i}.so"
                build.gcc(["-O3","-shared","-fPIC",*flags,"-x","c","-","-o",str(path)],build.c_source(parse(src)))
                fn=C.CDLL(str(path)).rill_high
                fn.argtypes,fn.restype=[C.c_uint64]*2,C.c_uint64
                for a,b in cases:
                    self.assertEqual(fn(a,b),a*b>>64)

    @unittest.skipUnless(build.cpu_avx2(),"AVX2 unavailable")
    def test_cross_backend(self):
        exprs=["a*8","a^a","a-a","b*0","(b&0)+a","1*b","(a<<7)|(a>>25)","a<<k","a>>b","a<<32","a>>4294967295",
               "(a>>33)^(a<<b)","k>>k","(a*b)<<((a+b)>>k)","(a>k)+(b<k)","(a^a>>16)*7"]
        for op in ("<","<=",">",">=","==","!="):
            exprs.extend([f"a{op}b",f"a if a{op}b else b",f"k if a{op}k else b+1",
                          f"a<<b if k{op}a else b>>a",f"7 if k{op}k else a"])
        src="\n".join(f"def map{i}(o,a,b,k:u32):store(o,{e})\ndef sum{i}(a,b,k:u32):return sum({e})"
                      for i,e in enumerate(exprs))
        funcs=parse(src)
        with tempfile.TemporaryDirectory() as d:
            for u in (0,1,2,4,8):
                asm,_=build.assemble(funcs,"direct" if u else "gcc","avx2",u or 1)
                if u:
                    for op in ("vpmaxud","vpminud","vpslld","vpsrlvd","vpblendvb"):
                        self.assertIn(op,asm)
                    self.assertNotIn("vpmulld",asm.split(".size rill_map0")[0])
                path=str(Path(d)/f"test{u}.so")
                build.gcc(["-shared","-x","assembler","-","-o",path],tag_symbols(asm,"test"))
                lib=C.CDLL(path)
                for f in funcs.values():
                    verify(lib,f,["test"],[*range(36),63,64,65,127,128,129,513])
