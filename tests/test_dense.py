"""Mechanically matched front ends must preserve source behavior and assembly."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from agent.dense import DIALECTS,pack,unpack,parse
from build import assemble


class Dense(unittest.TestCase):
    def test_examples(self):
        for name in ("examples/kernels.rill","examples/filters.rill","apps/grep.rill","apps/weather.rill","examples/lines.rill"):
            s=(ROOT/name).read_text()
            target="avx2" if name.endswith("kernels.rill") else "x86-64"
            def asm(text):
                return assemble(parse(text),"auto",target,4)[0]
            expected=asm(s)
            for mode in DIALECTS:
                for short in [True,False]:
                    dense=pack(s,mode,short)
                    self.assertEqual(expected,asm(unpack(dense,mode)))

    def test_record_shadow(self):
        src="""@record
class LongName: x:u64
@record
class a: y:u64; x:u64
def f(rows:Span[LongName])->u64:
    LongName=10
    return rows[0].x+LongName
def main():
    rows=LongName(1)
    rows[0].x=7
    print(f(rows))
    return 0
"""
        for mode in DIALECTS:
            for program in (src,src.split("def main")[0],src.replace("LongName=10","Span=10").replace("+LongName","+Span")):
                result=unpack(pack(program,mode,True),mode)
                self.assertEqual(parse(program)["f"].args,parse(result)["f"].args)
                self.assertEqual(assemble(parse(program),"auto","x86-64",4)[0],
                                 assemble(parse(result),"auto","x86-64",4)[0])

    def test_literals(self):
        s="""def main():
    say("汉 #{};如 U(x) S('b') 读(x)\\n")
    return 0
"""
        for mode in DIALECTS:
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/"sample.rd"
                f.write_text(pack(s,mode,True))
                out=Path(d)/"test"
                sp.run([sys.executable,ROOT/"agent/dense.py","build",f,"-o",out,"--mode",mode],check=True)
                self.assertEqual(sp.check_output([out]),"汉 #{};如 U(x) S('b') 读(x)\n".encode())

    def test_reject(self):
        for bad in ["{=0","{=0}}","{}","{?1{}=0}","{return 0}","{# test\n=0}","{回0}","{=0;\u202e}"]:
            with self.assertRaises(ValueError,msg=bad): unpack(bad)

    def test_hidden_results(self):
        import json
        root=ROOT/"bench/density/trial"
        trials=json.loads((root/"submissions.json").read_text())
        self.assertEqual(len(trials),6)
        for t in "ABC":
            rows=[entry["tasks"][t][0] for entry in trials]
            self.assertTrue(all(r["passed"]==r["total"]==45 for r in rows))
            self.assertEqual(len(set(r["asm"] for r in rows)),1)

    def test_reserved_names(self):
        for mode in DIALECTS:
            with self.assertRaises(ValueError):
                unpack("def U(x)->u64{=x+1}",mode)
            with self.assertRaises(ValueError):
                unpack("def \tU(x)->u64{=x+1}{print(U(3));=0}",mode)
            pack("def UI(x)->u64: return x",mode)
            pack("def add(out:Out[u64],x:In[u64]): store(out,x+1)",mode)
        self.assertIn("u64 (x)",unpack("{print(U (x));=0}"))

    def test_protect_source(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"a.out"
            f.write_text("{=0}")
            (Path(d)/"alias").hardlink_to(f)
            for args in [[],["-o","alias"]]:
                r=sp.run([sys.executable,ROOT/"agent/dense.py","build",f,*args],cwd=d,capture_output=True)
                self.assertEqual(r.returncode,1)
                self.assertEqual(f.read_text(),"{=0}")
