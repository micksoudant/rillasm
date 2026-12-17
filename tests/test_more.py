"""Conformance of the binary and numeric demos, including failed inputs."""
import math
import random
import shutil
import subprocess as sp
import tempfile
import unittest
from pathlib import Path
from test_portfolio import execute, ROOT, RILL


class More(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)
        for tag in ["factor","weather","unlz4","gray"]:
            sp.run([RILL,"build",ROOT/f"apps/{tag}.rill","-o",cls.path/tag],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @unittest.skipUnless(shutil.which("factor"),"GNU factor")
    def test_factor(self):
        rng=random.Random(3017)
        numbers=[0,1,2**64-1,18446743979220271189,3825123056546413051,341550071728321,4294967291**2]
        numbers.extend(2**i for i in range(64))
        numbers.extend(rng.getrandbits(64) for _ in range(150))
        data=" ".join(map(str,numbers)).encode()
        for args,src in [([],data),(["-h"],data),([],b"42\r\n+42 25\t+ 0 -bad 3\n"),
                         (["  +3","25","-h","--","12"],b"")]:
            p=execute(self.path/"factor",*args,data=src)
            ref=execute("factor",*args,data=src)
            self.assertEqual((p.stdout,p.returncode),(ref.stdout,ref.returncode))
            if not args and src==data:
                for n,line in zip(numbers,p.stdout.splitlines(),strict=True):
                    vals=list(map(int,line.split()[1:]))
                    self.assertEqual(vals,sorted(vals))
                    if n>1: self.assertEqual(math.prod(vals),n)
        self.assertEqual(execute(self.path/"factor",data=b"18446744073709551616").returncode,1)

    def test_weather(self):
        records="B;-1.0\nA;1.0\nA;1.1\nB;-1.1\n😀;2.0\n\ue000;3.0\n"+"Å"*50+";0.0\n"+"A;1.1\nA;1.0\n"*25000
        expected="{A=1.0/1.1/1.1, B=-1.1/-1.0/-1.0, "+"Å"*50+"=0.0/0.0/0.0, 😀=2.0/2.0/2.0, \ue000=3.0/3.0/3.0}\n"
        self.assertEqual(execute(self.path/"weather",data=records.encode()).stdout,expected.encode())
        for s in [b"X;1.x",b";1.0",b"X;100.0",b"a"*101+b";0.0"]:
            self.assertNotEqual(execute(self.path/"weather",data=s).returncode,0)

    @unittest.skipUnless(shutil.which("lz4"),"LZ4")
    def test_frames(self):
        rng=random.Random(920)
        for flags in [["-B4","-BX"],["-B5","--no-frame-crc"]]:
            for n in [0,1,3,7,10,15,16,17,255,65535,65536,65537,131091,200000]:
                for raw in [rng.randbytes(n),(b"foo"*n)[:n]]:
                    frame=sp.check_output(["lz4","-q","-c","-BI",*flags],input=raw)
                    dec=execute(self.path/"unlz4",data=frame*2)
                    self.assertEqual((dec.returncode,dec.stdout),(0,raw*2))
        good=sp.check_output(["lz4","-q","-c","-BI","-BX"],input=b"foo"*50000)
        for bad in [good[:-1],good[:6],bytes.fromhex("04224d186040820600000010610100106200000000"),
                    *(good[:i]+bytes([good[i]^1])+good[i+1:] for i in [0,6,12,len(good)-1])]:
            self.assertNotEqual(execute(self.path/"unlz4",data=bad).returncode,0)

    @unittest.skipUnless(shutil.which("cjpeg") and shutil.which("djpeg"),"libjpeg-turbo")
    def test_gray(self):
        for w,h in [(1,1),(17,9),(64,78),(551,321)]:
            for q in (50,90,98):
                raw=f"P5\n{w} {h}\n255\n".encode()+random.Random(w).randbytes(w*h)
                src=sp.check_output(["cjpeg","-quality",str(q),"-grayscale","-optimize"],input=raw)
                ref=sp.check_output("djpeg -strict -grayscale -dct int -pnm".split(),input=src)
                p=execute(self.path/"gray",data=src)
                self.assertEqual((p.stdout,p.returncode),(ref,0))
                self.assertNotEqual(execute(self.path/"gray",data=src[:-2]).returncode,0)

    def test_conditions(self):
        src=b"def main():\n    if 1 and (2==2 if 3 else 4==5): print(9)\n    return 0"
        self.assertEqual(execute(RILL,"run","-",data=src).stdout,b"9\n")

    def test_primitives(self):
        for target in ["portable","x86-64","dispatch"]:
            exe=self.path/target
            sp.run([RILL,"build","--target",target,ROOT/"examples/lines.rill","-o",exe],check=True)
            for n in [0,1,63,64,65,65536,65553]:
                data=random.Random(n).randbytes(n)
                self.assertEqual(execute(exe,data=data).stdout,str(data.count(10)).encode()+b"\n")
        p=execute(RILL,"run","-",data=b"def main(): print(pick(2,1,2)); print(pick(1,1,18446744073709551615)); return 0")
        self.assertEqual(p.stdout,b"0\n18446744073709551615\n",p.stderr)
        asm=execute(RILL,"asm","-","--target","avx2","--backend","direct",data=b"def twice(a): return sum(a+a)")
        self.assertIn(b"vpaddd ymm0, ymm0, YMMWORD PTR",asm.stdout)
        self.assertIn(b"imul eax, eax, 2",asm.stdout)
