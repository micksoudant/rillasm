"""Wire reads, name compatibility and grayscale decoder regressions."""
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
READS="""def main():
 s=slurp()
 b=buffer(len(s)*8)
 for i in range(len(s)-1): save16(b,i*2,be16(s,i))
 write(b,(len(s)-1)*2)
 for i in range(len(s)-3): save32(b,i*4,be32(s,i))
 write(b,(len(s)-3)*4)
 for i in range(len(s)-7): save64(b,i*8,be64(s,i))
 write(b,(len(s)-7)*8)
 return 0
"""


class Wire(unittest.TestCase):
    def test_reads(self):
        src=b"".join(i.to_bytes(2,"big") for i in range(65536))+random.Random(777).randbytes(10007)
        expected=bytearray()
        for w in (2,4,8):
            for i in range(len(src)-w+1):
                expected.extend(src[i:i+w][::-1])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            # Single-source and forced byte-wise implementations use the same contract.
            for cc,runner in [("gcc",[]),("aarch64-linux-gnu-gcc",["qemu-aarch64-static"])]:
                if runner:
                    runner=[shutil.which("qemu-aarch64-static") or "qemu-aarch64"]
                    if not shutil.which(cc) or not shutil.which(runner[0]): continue
                target="aarch64" if runner else "x86-64"
                code=sp.check_output([RILL,"c","-","--target",target],input=READS.encode())
                for options in ([],["-U__BYTE_ORDER__"]):
                    sp.run([cc,"-O3","-static",*options,"-x","c","-","-o",d/"exe"],input=code,check=True)
                    result=sp.check_output([*runner,d/"exe"],input=src)
                    self.assertTrue(result==expected,(cc,options))

    def test_bounds_and_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for w in (16,32,64):
                src=f"def main(): b=slurp(); v:u{w}=be{w}(b,number(arg(1))); print(v); return 0"
                sp.run([RILL,"build","-","-o",d/"exe"],input=src.encode(),check=True)
                b=bytes(range(1,2+w//8))
                for i in (0,1,2,2**64-1):
                    p=sp.run([d/"exe",str(i)],input=b,cwd=d,capture_output=True)
                    if i<=1:
                        self.assertEqual(p.returncode,0)
                        self.assertEqual(int(p.stdout),int.from_bytes(b[i:i+w//8],"big"))
                    else:
                        self.assertNotEqual(p.returncode,0)
                        self.assertFalse(p.stdout)

    def test_shadow(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            body="def main(): print(be16(1)+be32(2)+be64(3)); return 0"
            defs=[f"def be{w}(x)->u64: return x+{w}\n" for w in (16,32,64)]
            (d/"lib.rill").write_text("".join("@export\n"+f for f in defs))
            for prefix in ("".join(defs),"from lib import be16,be32,be64\n"):
                (d/"main.rill").write_text(prefix+body)
                self.assertEqual(sp.check_output([RILL,"run",d/"main.rill"]),b"118\n")


@unittest.skipUnless(shutil.which("cjpeg") and shutil.which("djpeg"),"libjpeg-turbo")
class Gray(unittest.TestCase):
    def test_markers(self):
        src=sp.check_output("cjpeg -baseline -grayscale -quality 90".split(),
                            input=b"P5\n17 9\n255\n"+bytes(range(153)))
        pos=src.index(b"\xff\xda")
        def table(s):
            return src[:pos]+s+src[pos:]
        def end(s):
            return src[:-2]+s+src[-2:]
        big=bytes.fromhex("ffc4011401")+bytes(8)+bytes([255,2])+bytes(6+257)
        ref="djpeg -strict -grayscale -dct int -pnm".split()
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"gray"
            sp.run([RILL,"build",ROOT/"apps/gray.rill","-o",exe],check=True)
            for good in (src,table(bytes.fromhex("ffdd00040000")),end(bytes.fromhex("ffdc00040009")),
                         end(bytes.fromhex("ffffdc00040009ff"))):
                self.assertEqual(sp.check_output([exe],input=good),sp.check_output(ref,input=good))
            self.assertNotEqual(sp.run(ref,input=table(big),capture_output=True).returncode,0)
            for bad in (table(big),table(bytes.fromhex("ffdd00040001")),table(bytes.fromhex("ffdd000300")),
                        end(bytes.fromhex("ffdc00040008")),end(bytes.fromhex("ffdc0003")),
                        end(bytes.fromhex("ffff00")),src[:-2],src[:-5]+src[-2:]):
                p=sp.run([exe],input=bad,capture_output=True,cwd=tmp)
                self.assertEqual((p.returncode,p.stdout),(1,b""))
