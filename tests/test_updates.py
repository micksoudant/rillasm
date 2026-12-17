"""Checked updates must take the old value before evaluating an aliasing RHS."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
ORDER="""@record
class Cell:
 x:i64
def idx(a:buf)->u64:
 say("i")
 a[0]+=1
 return 0
def rhs(a:buf)->u8:
 say("r")
 a[0]=100
 return 3
def mutate(a:Span[Cell])->i64:
 a[0].x=100
 return 3
def main():
 a=buffer(1)
 b=slice(a,0,1)
 a[0]=5
 a[idx(a)]+=rhs(b)
 print(a[0])
 c=Cell(1)
 j=u16(0)
 c[j].x=5
 c[j].x//=mutate(c)
 print(c[0].x)
 c[0].x=5
 c[0].x%=mutate(c)
 print(c[0].x)
 return 0
"""
BOUNDS="""def side()->u8:
 say("rhs")
 return 2
def main():
 {setup}
 i=u32(1)
 a[i]+=side()
 return 0
"""


class Updates(unittest.TestCase):
    def test_order(self):
        targets=["x86-64","portable","dispatch"]
        if shutil.which("aarch64-linux-gnu-gcc") and (shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")):
            targets.append("aarch64")
        for t in targets:
            with self.subTest(target=t):
                self.assertEqual(sp.check_output([RILL,"run","-","--target",t],input=ORDER.encode()),b"ir9\n1\n2\n")

    def test_widths_and_forms(self):
        src=b"""def main():
 a:Buf[u16]=zeros(3)
 i=u8(1)
 j=u16(1)
 k=u32(1)
 a[i]=65535
 a[j]+=2
 a[k]<<=17
 a[i]*=65535
 print(a[k])
 s="xy"
 print(s[k])
 b=buffer(2)
 b[j]=255
 b[k]+=1
 print(b[i])
 return 0
"""
        for op in ("compact","expand"):
            text=sp.check_output([RILL,op,"-"],input=src)
            self.assertEqual(sp.check_output([RILL,"run","-"],input=text),b"65534\n121\n0\n")

    def test_reject(self):
        for src,code in [
            ("def f(a:In[u32]): a[0]+=1","E_ACCESS"),
            ("def f(a:Out[u32]): a[0]+=1","E_ACCESS"),
            ("def f(a:text): a[0]+=1","E_ACCESS"),
            ("def f(a:buf,i:i32): a[i]+=1","E_MISMATCH"),
            ("def f(a:buf,i:f64): a[i]=1","E_MISMATCH"),
            ("def f(a:buf,i:u8): a[i+1]+=1","E_MISMATCH"),
            ("def f(a:buf,i:u8): a[i]+=256","E_LITERAL"),
            ("def f(a:buf): a[read(a)]+=1","E_BUILTIN")]:
            with self.subTest(src=src):
                p=sp.run([RILL,"check","-","--json"],input=src.encode(),capture_output=True)
                self.assertEqual(p.returncode,1,p)
                self.assertEqual(json.loads(p.stderr)["error"]["code"],code)

    def test_bounds_before_rhs(self):
        with tempfile.TemporaryDirectory() as d:
            for setup in ("a=buffer(1)","a:Buf[u8]=zeros(1)"):
                src=BOUNDS.format(setup=setup)
                exe=Path(d)/"app"
                sp.run([RILL,"build","-","-o",exe],input=src.encode(),check=True)
                p=sp.run([exe],cwd=d,capture_output=True)
                self.assertNotEqual(p.returncode,0)
                self.assertEqual(p.stdout,b"")

    def test_heatmap_assembly(self):
        app=ROOT/"examples/projects/heatmap/main.rill"
        original=json.loads((ROOT/"bench/heatmap/answers.json").read_text())[9]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"main.rill"
            p.write_text(original["main"])
            p.with_name("view.rill").write_text(original["view"])
            for t in ("portable","x86-64","dispatch"):
                def asm(source):
                    return sp.check_output([RILL,"asm",source,"--target",t])
                self.assertEqual(asm(app),asm(p))
