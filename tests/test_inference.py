"""A literal on either side gets the same width, including at a rounding boundary."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import unittest

RILL=Path(__file__).resolve().parents[1]/"rill"
SOURCE="""def nextval(x:f32)->f32:return x
def main():
 x:f32=2
 a=1.5+x
 b=x+1.5
 c=1.5 if x>0 else x
 d=x if x<0 else 1.5
 e=(1.25+0.25)+nextval(x)
 f=1.5+2.0
 print(a)
 print(b)
 print(c)
 print(d)
 print(e)
 print(f)
 print(-1.5<x)
 print(x> -1.5)
 print((1.0+0.000000059604644775390625)==x/2)
 print(x/2==(1.0+0.000000059604644775390625))
 print((1.0+0.000000059604644775390625)==1.0)
 print(1.000000059604644775390625 if x>0 else x)
 if 1+1 and -1 and ~0:print(42)
 if 18446744073709551615+1:print(43)
 print((1-1) or 8)
 if 1+2 or 3//0:print(44)
 tiny:u8=0
 z=255+1 if True else tiny
 print(z)
 if (255+1 if True else tiny):print(45)
 if z:print(46)
 if not (tiny if False else 255+1):print(47)
 if (2 if True else 3//0):print(48)
 wider:u16=255
 print((not tiny)+255)
 print((not tiny)+wider)
 print(wider+(not tiny))
 if ((not tiny) if True else wider):print(49)
 if (wider if False else (not tiny)):print(50)
 return 0
"""
EXPECTED=b"3.5\n3.5\n1.5\n1.5\n3.5\n3.5\n1\n1\n1\n1\n0\n1\n42\n1\n44\n0\n47\n48\n0\n256\n256\n49\n50\n"


def cli(cmd,source,*args):
    return sp.check_output([RILL,cmd,"-",*args],input=source.encode())


class Inference(unittest.TestCase):
    def test_expression_width(self):
        # Halfway to the next f32 rounds down at 1. A free expression uses f64.
        targets=["x86-64","portable","dispatch"]
        if shutil.which("aarch64-linux-gnu-gcc") and (shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")):
            targets.append("aarch64")
        explicit=cli("expand",SOURCE).decode()
        for name in "abcde":
            self.assertIn(f"{name}: f32 =",explicit)
        self.assertIn("f: f64 =",explicit)
        compact=cli("compact",explicit).decode()
        for target in targets:
            with self.subTest(target=target):
                args=["--target",target]
                self.assertEqual(cli("run",SOURCE,*args),EXPECTED)
                asm=cli("asm",SOURCE,*args)
                self.assertEqual(cli("asm",explicit,*args),asm)
                self.assertEqual(cli("asm",compact,*args),asm)

    def test_strong_widths_and_bad_conditions(self):
        for body in ("z=x+y","z=y+x","z=1.5+x+y","z=1.5+y+x","z=x if True else y",
                     "z=f64(1.5)+x","z=x==y","z=(1.5+i)","z=i+1.5",
                     "if x: return 1","if 1.5+1: return 1","if i<2<3: return 1",
                     "if (u8(1) if True else u16(1)): return 1",
                     "if (256 if True else u8(1)): return 1"):
            with self.subTest(body=body):
                src="def main():\n x:f32=2\n y:f64=1\n i=1\n "+body+"\n return 0"
                p=sp.run([RILL,"check","-","--json"],input=src.encode(),capture_output=True)
                self.assertEqual(p.returncode,1,p.stdout)
                err=json.loads(p.stderr)["error"]
                self.assertIn(err["code"],("E_MISMATCH","E_TEST","E_LITERAL"))
                self.assertEqual(err["line"],5)
