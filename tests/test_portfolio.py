"""Contract tests for the scoped CLI demos, independent of the tuning inputs."""
import os
from pathlib import Path
import random
import re
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/"skills/rillasm"
RILL=ROOT/"rill"


def execute(*args,data=b"",**kw):
    return sp.run(args,input=data,env={**{k:v for k,v in os.environ.items() if k!="POSIXLY_CORRECT"},"LC_ALL":"C"},timeout=15,capture_output=True,**kw)


class Language(unittest.TestCase):
    def test_examples(self):
        for doc in [SKILL/"SKILL.md",*(SKILL/"references").glob("*.md")]:
            for code in re.findall(r"```(?:python|rill)\n(.*?)```",doc.read_text(),re.S):
                r=execute(RILL,"asm","-",data=code.encode())
                self.assertEqual(r.returncode,0,(doc,r.stderr))

    def test_iteration(self):
        program=b'''def main():
    s="abc"
    for c in s:
        s=""
        print(c)
    for c in s: print(0)
    for i in range(1,8,2): print(i)
    for i in range(18446744073709551614,18446744073709551615,2): print(i)
    x:f32=2.0
    if 1 and 1.0<x: print(first())
    say(argument())
    return 0
'''
        p=execute(RILL,"run","-",data=program)
        self.assertEqual(p.stdout,b"97\n98\n99\n1\n3\n5\n7\n18446744073709551614\n1\n",p.stderr)

    def test_print_error(self):
        if not Path("/dev/full").exists(): self.skipTest("requires /dev/full")
        with open("/dev/full","wb") as out:
            p=sp.run([RILL,"run","-"],input=b"def main(): print(17); return 0",stdout=out,stderr=sp.PIPE)
            self.assertEqual(p.returncode,1)

    def test_masks(self):
        src=b'''def main():
    b=buffer(65)
    for i in range(64): b[i+1]=u8(i*4)
    x=get(b,1)
    print(mask(x))
    print(match(x,124))
    print(match(x,252))
    print(between(x,60,128))
    print(between(x,128,60))
    print(between(x,0,255))
    return 0
'''
        for target in ["portable","x86-64","dispatch","native"]:
            p=execute(RILL,"run","-","--target",target,data=src)
            self.assertEqual(list(map(int,p.stdout.split())),[0xffffffff00000000,1<<31,1<<63,((1<<18)-1)<<15,0,2**64-1],p.stderr)


class Programs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)
        for tag in ["wc","cut","grep","transpose","life"]:
            sp.run([RILL,"build",ROOT/f"apps/{tag}.rill","--target","dispatch","-o",cls.path/tag],check=True)
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compare(self,tag,ref,args,data):
        if not shutil.which(ref[0]): self.skipTest("requires "+ref[0])
        a=execute(*ref,data=data)
        b=execute(self.path/tag,*args,data=data)
        self.assertEqual((b.returncode,b.stdout),(a.returncode,a.stdout),(tag,a.stderr,b.stderr))

    def test_text(self):
        rng=random.Random(9217)
        for data in [b"",b"\x00\t\n\v\f\r Ab abc",b"x"*131071+b"ababc\nabc\0abc\n",rng.randbytes(40000),
                     b",abc,hello,\nabc\n\n,,\nabcabc\nabcc\x00",b"a"*63+b" b"*30000]:
            self.compare("wc",["wc","-lwc"],[],data)
            for needle in ["abc","x","aaa","never","", "aaaab"]:
                self.compare("grep",["grep","-aFc",needle],[needle],data)
            for fields in ["1","2,1,1","3,2-4","-2,4-","8-","59-600"]:
                for s in ([],["-s"]):
                    args=["-d,","-f"+fields,*s]
                    self.compare("cut",["cut",*args],args,data)
        f=self.path/"test.txt"
        f.write_bytes(b"word "*220000)
        self.compare("wc",["wc","-lwc",f],[f],b"")

    def test_images(self):
        rng=random.Random(79)
        for w,h in [(1,1),(3,2),(1,4097),(31,33),(63,4),(64,19),(65,2),(127,99)]:
            p=f"P6\n{w} {h}\n255\n".encode()+rng.randbytes(w*h*3)
            self.compare("transpose",["pamflip","-transpose"],[],p)
            t=execute(self.path/"transpose",data=p,check=True)
            self.assertEqual(execute(self.path/"transpose",data=t.stdout).stdout,p)
            self.assertNotEqual(execute(self.path/"transpose",data=p[:-1]).returncode,0)
            q=f"P4\n{w} {h}\n".encode()+rng.randbytes(((w+7)//8)*h)
            self.compare("life",["pbmlife"],[],q)
        self.compare("life",["pbmlife"],[],b"P1\n3 3\n111\n# rows\n000\n111\n")
