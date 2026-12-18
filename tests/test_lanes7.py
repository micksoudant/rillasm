"""Checked unsigned rewrites, including noncontiguous masks and top-bit counts."""
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from core import Error, parse
import emit


class LaneRewrites(unittest.TestCase):
    def test_select(self):
        for width in (8,16,32,64):
            def lane(expr):
                return parse(f"f(x,$k):u{width}="+expr)[0].lane
            for op,inv in (("==","!="),("!=","=="),("<",">="),(">=","<"),(">", "<="),("<=",">")):
                cond = "x"+op+"k"
                self.assertEqual(lane(cond+"?1:0"),lane(cond))
                self.assertEqual(lane(cond+"?0:1"),lane("x"+inv+"k"))
                self.assertEqual(lane(cond+"?2:0").kind,"select")
            self.assertEqual(lane("x-0"),lane("x"))
            self.assertEqual(lane("0-x").kind,"-")
            self.assertEqual(lane("x&0-1"),lane("x"))
            self.assertEqual(lane("x&0-2").kind,"&")
        self.assertEqual(parse("f(x):f32=x-0")[0].lane.kind,"-")
        for bad in ("x>0?1:bad*0","x>0?0:1/0","x>0?1:256","0&out"):
            with self.assertRaises(Error):
                parse(":="+bad)

    def test_wide(self):
        for w,t in ((8,16),(8,32),(8,64),(16,32),(16,64),(32,64)):
            def lane(expr):
                return parse(f"f(x,$k):u{w}->u{t}="+expr)[0].lane
            top = 1<<(w-1)
            mask = 2*top-1
            for x in ("k","x"):
                self.assertEqual(lane(f"{mask}&{x}"),lane(x))
                for test in (f"{x}&{top}",f"{top}&{x}"):
                    for cond in (f"{test}!=0",f"{top}=={test}",f"0=={test}?0:1"):
                        self.assertEqual(lane(cond),lane(f"{x}>={top}"))
                    self.assertEqual(lane(f"{test}!={top}"),lane(f"{x}<{top}"))
            self.assertEqual(lane(f"x*k&{(1<<(w*2))-1}"),lane("x*k"))
            self.assertEqual(lane(f"x*k&{mask*mask}").kind,"&")
            self.assertEqual(lane(f"x+1&{mask}").kind,"&")
            for expr in (f"x+1&{top}!=0",f"x&{top//2}!=0",f"x&{top}!=1"):
                self.assertEqual(lane(expr).kind,"!=")

    def test_direct_equivalence(self):
        def asm(expr):
            return emit.assemble(parse("u64="+expr),"x86-64","direct",4)
        for expr,control in (("(x&128)!=0","x>127"),("x>=128?1:0","x>127"),
                             ("x*x%65536","x*x"),("255&x","x")):
            self.assertEqual(asm(expr),asm(control))

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64")
    def test_streams(self):
        data = bytes(range(256))*257+b"\x7f\x80\xff"
        with tempfile.TemporaryDirectory() as d:
            for src,ref in (("u64=128&x==0?0:1",lambda x:x>>7),
                            ("u64=x&128!=128",lambda x:x<128),
                            ("u64=x*x%65536",lambda x:x*x),
                            (":=x+1>127?0:1",lambda x:((x+1)&255)<=127)):
                sp.run([ROOT/"rill","build","-","--backend","direct","-o","run"],
                       input=src,text=True,cwd=d,check=True,timeout=15)
                for n in (0,1,15,16,17,len(data)):
                    expected = list(map(ref,data[:n]))
                    out = sp.check_output(["./run"],cwd=d,input=data[:n],timeout=5)
                    self.assertEqual(out,bytes(expected) if src.startswith(":=")
                                     else f"{sum(expected)}\n".encode())
