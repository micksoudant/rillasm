"""One logical input position across nested readers and changes of source."""
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile
import unittest

RILL=Path(__file__).resolve().parents[1]/"rill"


class Streams(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.targets=["x86-64"]
        if shutil.which("aarch64-linux-gnu-gcc") and shutil.which("qemu-aarch64-static"):
            self.targets.append("aarch64")

    def cases(self,src,pairs):
        for target in self.targets:
            exe=self.d/target
            sp.run([RILL,"build","-","--target",target,"-o",exe],input=src.encode(),check=True)
            cmd=(["qemu-aarch64-static"] if target=="aarch64" else [])+[exe]
            for data,out in pairs:
                with self.subTest(target=target,length=len(data)):
                    got=sp.check_output(cmd,cwd=self.d,input=data,timeout=5)
                    self.assertEqual(got,out)

    def test_select(self):
        (self.d/"input").write_bytes(b"B\x00\xff")
        self.cases("""def main():
 a:u32=read_byte()
 print(a)
 source("input")
 b:u32=read_byte()
 print(b)
 t=slurp()
 write(t)
 c:u32=read_byte()
 print(c)
 source("-")
 tail=slurp()
 write(tail)
 return 0
""",[(b"Astdin",b"65\n66\n\x00\xff4294967295\nstdin")])

    def test_break(self):
        self.cases("""def main():
 for part in records(100):
  write(part)
  break
 for rest in records(100): write(rest)
 return 0
""",[(x,x) for x in (b"first\nsecond",b"",b"\n",b"\n"*97+b"a"*4097+b"\ntext")])

    def test_nested(self):
        self.cases("""def take():
 for part in records(7):
  write(part)
  return
def main():
 for b in records(31):
  write(b)
  take()
  for chunk in chunks(3):
   write(chunk)
   break
  break
 s=slurp()
 write(s)
 return 0
""",[(x,x) for x in (b"first\nsecond line extends outside the read\nthird", b"first\nsecond",b"\ntail")])

    def test_mix(self):
        rng=random.Random(222)
        pairs=[]
        for n in [0,1,2,7,17,100,8191,8192,8193,20000,65537]:
            x=bytes(rng.choice([0,10,255,42,19]) for _ in range(n))
            pairs.append((x,x))
        self.cases("""def main():
 t=buffer(7)
 while True:
  c:u32=read_byte()
  if c==4294967295:break
  t[0]=u8(c)
  write(t,1)
  for b in records(13):
   write(b)
   break
  n=read(t)
  write(t,n)
 return 0
""",pairs)

    def test_repeat(self):
        self.cases("""def main():
 for i in range(2):
  for b in records(20):
   write(b)
   break
 return 0
""",[(b"one\ntwo",b"one\ntwo")])
