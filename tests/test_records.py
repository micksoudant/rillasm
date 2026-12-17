from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
HEAD="""@record
class Pair:
    sign:u8
    val:i64
"""


class Records(unittest.TestCase):
    def check(self,src,cmd="check"):
        with tempfile.TemporaryDirectory() as d:
            return sp.run([RILL,cmd,"-"],input=HEAD+src,text=True,capture_output=True,cwd=d)

    def test_storage(self):
        src="""def step(p:Span[Pair])->u64:
    p[0].val+=1
    return 1
def main():
    a=Pair(3)
    b=span(a,1,2)
    a[1].val=-10
    b[step(b)].val+=2
    x=Pair()
    y=Pair()
    x.val=b[0].val
    y=x
    x.val=0
    print(y.val)
    print(a[2].val)
    print(len(b))
    return 0
"""
        p=self.check(src,"run")
        self.assertEqual(p.stdout,"-9\n2\n2\n",p.stderr)
        self.assertNotIn("step",self.check(src,"header").stdout)

    def test_invalid(self):
        for src,code in [
            ("ROW=1\n@record\nclass ROW: a:u64","E_DUP"),
            ("@record\nclass count: a:u64","E_NAME"),
            ("@record\nclass Bad: a:buf","E_LIFETIME"),
            ("@record\nclass Bad: a:Span[Pair]","E_LIFETIME"),
            ("@record\nclass Bad: a:Pair","E_LIFETIME"),
            ("@record\nclass Bad: a:u64; a:u8","E_FIELD"),
            ("def f(a:Span[Pair])->Span[Pair]: return a","E_LIFETIME"),
            ("def f(a:Span[Pair]): b=Pair(1); a=b","E_LIFETIME"),
            ("def f(): a=Pair(2); a[0].missing=2","E_FIELD"),
            ("def f(): a=Pair(2); a[0].sign=256","E_LITERAL"),
            ("def f(): a=Pair(2); save64(a,0,1)","E_MISMATCH"),
            ("def f():\n for b in chunks(20): a=slice(b,0,0)\n print(len(a))","E_UNKNOWN"),
            ("def f():\n a=buffer(1)\n for b in records(20): a=slice(b,0,0)","E_LIFETIME"),
            ("def f():\n for i in range(1): a=Pair(1)\n print(a[0].val)","E_UNKNOWN")]:
            with self.subTest(src=src):
                self.assertIn(code,self.check(src).stderr)
        for src in ["a=Pair(0); print(a[0].val)","a=Pair(18446744073709551615)",
                    "a=Pair(2); b=span(a,1,18446744073709551615)",
                    "a=Pair(1); a[18446744073709551615].val=1"]:
            self.assertNotEqual(self.check("def main(): "+src+"; return 0","run").returncode,0)

    def test_module(self):
        with tempfile.TemporaryDirectory() as d:
            dep=Path(d)/"lib.rill"
            main=Path(d)/"main.rill"
            dep.write_text("@export\n"+HEAD+"@export\ndef incr(a:Span[Pair]): a[0].val+=1")
            main.write_text("from lib import Pair,incr\ndef main(): a=Pair(1); incr(a); print(a[0].val); return 0")
            self.assertEqual(sp.check_output([RILL,"run",main]),b"1\n")
            self.assertIn(b'"layouts":{"a":"lib.Pair"}',sp.check_output([RILL,"symbols",main,"--name","incr"]))
            main.write_text("from lib import incr\n"+HEAD+"def main(): a=Pair(1); incr(a); return 0")
            self.assertIn(b"E_SPAN",sp.run([RILL,"check",main],capture_output=True).stderr)
            (Path(d)/"ops.rill").write_text("from lib import Pair\n@export\ndef bump(x:Span[Pair]): x[0].val+=2")
            main.write_text("from lib import Pair\nfrom ops import bump\ndef main(): a=Pair(1); bump(a); print(a[0].val); return 0")
            self.assertEqual(sp.check_output([RILL,"run",main]),b"2\n")
            dep.write_text("@export\ndef leak(a:buf)->buf: return slice(a,0,1)")
            main.write_text("from lib import leak\ndef main(): return 0")
            self.assertIn(b"E_LIFETIME",sp.run([RILL,"check",main],capture_output=True).stderr)

    def test_weather(self):
        data="B;-1.0\nA;1.0\nA;1.1\nB;-1.1\n😀;2.0\n\ue000;3.0\n"+"Å"*50+";0.0\n"+"A;1.1\nA;1.0\n"*25000
        expected="{A=1.0/1.1/1.1, B=-1.1/-1.0/-1.0, "+"Å"*50+"=0.0/0.0/0.0, 😀=2.0/2.0/2.0, \ue000=3.0/3.0/3.0}\n"
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"weather"
            sp.run([RILL,"build",ROOT/"examples/projects/weather.rill","-o",exe],check=True)
            self.assertEqual(sp.check_output([exe],input=data.encode()),expected.encode())
            for s in [b"Missing\nB;1.0\n",b"X;1.x",b";1.0",b"X;100.0",b"a"*101+b";0.0"]:
                self.assertNotEqual(sp.run([exe],input=s,capture_output=True).returncode,0)
