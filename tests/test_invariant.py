"""Direct reductions with unused inputs must preserve ABI and width."""
import ctypes as ct
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"
AVX2 = platform.machine()=="x86_64" and "avx2" in Path("/proc/cpuinfo").read_text().split()
PROGRAM = """repeat xk=k+1
zero x=x-x
fixed x=0xffffffff
scale xk=k*k*0x80000001
mixed($a,x,$b,y,$c):u32=(a<b?c<<b:a>>c)+(a==b)
"""
MASK = 2**32-1


def direct(src,unroll=4):
    return sp.check_output([RILL,"asm","-","--target","avx2","--backend","direct",
                            "--unroll",str(unroll)],input=src,text=True)


class InvariantSum(unittest.TestCase):
    def test_loops(self):
        for line in PROGRAM.splitlines():
            self.assertNotIn("jb ",direct(line))
        for src in ("i xk:=k+1","i xk=x+k","i xk=k>0?x:0"):
            self.assertIn("jb ",direct(src))

    @unittest.skipUnless(AVX2,"requires Linux AVX2")
    def test_caller(self):
        u,p,n = ct.c_uint32,ct.POINTER(ct.c_uint32),ct.c_uint64
        data = (u*1025)()
        with tempfile.TemporaryDirectory() as tmp:
            for unroll in (1,2,4,8):
                so = Path(tmp)/f"case{unroll}.so"
                sp.run(["gcc","-shared","-x","assembler","-","-o",so],text=True,
                       input=direct(PROGRAM,unroll),check=True,timeout=10)
                lib = ct.CDLL(str(so))
                def bind(name,*types):
                    fn = getattr(lib,"rill_"+name)
                    fn.restype,fn.argtypes = u,types
                    return fn
                repeat = bind("repeat",p,u,n)
                zero = bind("zero",p,n)
                fixed = bind("fixed",p,n)
                scale = bind("scale",p,u,n)
                mixed = bind("mixed",u,p,u,p,u,n)
                edges = [0,1,7,31,32,33,2**31,MASK-1,MASK]
                for length in (0,1,7,8,31,32,33,1025):
                    self.assertEqual(zero(data,length),0)
                    self.assertEqual(fixed(data,length),(-length)&MASK)
                    for a in edges:
                        self.assertEqual(repeat(data,a,length),((a+1)*length)&MASK)
                        self.assertEqual(scale(data,a,length),(a*a*0x80000001*length)&MASK)
                        for b in edges:
                            c = MASK-b
                            term = (c<<(b%32) if a<b else a>>(c%32))+(a==b)
                            self.assertEqual(mixed(a,data,b,data,c,length),(term*length)&MASK)
