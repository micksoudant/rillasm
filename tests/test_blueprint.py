"""Static method expansion must retain ordinary RillASM semantics."""
from pathlib import Path
import shutil
import subprocess as sp
import unittest

from agent.blueprint import checked,Error
ROOT=Path(__file__).resolve().parents[1]
FLAGS=ROOT/"bench/blueprints"
SOURCE=(FLAGS/"score.bp").read_text()


class Blueprints(unittest.TestCase):
    def test_identity(self):
        ordinary=(FLAGS/"score.rill").read_bytes()
        code=checked(SOURCE).encode()
        def run(src,*args):
            return sp.check_output([ROOT/"rill",args[0],"-",*args[1:]],input=src)
        self.assertEqual(run(code,"compact","-q"),ordinary)
        for cmd in ("c","header","symbols"):
            if cmd=="symbols":
                import json
                def shapes(s):
                    return {k:{n:v for n,v in f.items() if n!="line"}
                            for k,f in json.loads(run(s,cmd))["symbols"].items()}
                self.assertEqual(shapes(code),shapes(ordinary))
            else:
                self.assertEqual(run(code,cmd),run(ordinary,cmd))
        targets=["x86-64","portable"]
        if shutil.which("aarch64-linux-gnu-gcc"):
            targets.append("aarch64")
        for t in targets:
            self.assertEqual(run(code,"asm","--target",t),run(ordinary,"asm","--target",t))

    def test_span_receiver(self):
        src=SOURCE.split("def main")[0]+"""def main():
 a=Stats(2)
 s=span(a,1,1)
 s.add(1,2,3)
 print(a[0].n)
 print(a[1].n)
 return 0
"""
        self.assertEqual(sp.check_output([ROOT/"rill","run","-"],input=checked(src).encode()),b"0\n32\n")

    def test_method_arity(self):
        with self.assertRaises(Error) as failure:
            checked(SOURCE.replace(",b[j+2]",""))
        err=failure.exception
        self.assertEqual((err.info["line"],err.info["code"]),(6,"E_ARITY"))
        self.assertEqual(str(err),"Stats.add(x:u8,z:u8,y:u8) got 2")

    def test_positional(self):
        for args in ("x=1,y=4,z=3","*b"):
            with self.assertRaises(Error) as failure:
                checked(SOURCE.replace("b[j],b[j+2],b[j+1]",args))
            self.assertEqual(failure.exception.info["line"],6)
            self.assertIn("explicit positional",str(failure.exception))
        for args in ("a,*args","a,**kw","a,*,x:u8","a,x:u8=0"):
            with self.assertRaisesRegex(ValueError,"method"):
                checked(SOURCE.replace("a,x:u8,z:u8,y:u8",args))

    def test_reject(self):
        for old,new in (("class Stats:","class Stats(Base):"),("Stats(1)","Stats()"),
                        ("def add(a,","def add(a:u64,"),("def add(a,x:u8,z:u8,y:u8)","def add()"),
                        ("s.add(","s.unknown("),("s.add(","add(s,"),("s.add(","span(s,0,1).add("),
                        ("n:u64","n:buf"),("def add","def ａｄｄ"),("add","slurp"),("add","n"),
                        ("add","main"),("add","span"),("add","count"),("add","batch"),
                        ("class Stats:","class Other:n:u64\nclass Stats:")):
            with self.subTest(new=new),self.assertRaises((ValueError,Error)):
                bad=SOURCE.replace(old,new)
                if new.startswith("class Other"):
                    bad=bad.replace("s=Stats(1)","s=Other(1)")
                checked(bad)
        for extra in ("def add(a):return\n","from z import add\n","class Foo:\n x:u8\n def add(a):return\n"):
            with self.assertRaises((ValueError,Error)):
                checked(extra+SOURCE)
