"""Integration contracts for the user-facing applications and portable lowering."""
import base64
import hashlib
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RILL = ROOT / "rill"


def execute(*args, data=b"", **kw):
    return sp.run(args, input=data, capture_output=True, timeout=15, **kw)


class Apps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.temp.name)
        cls.apps = []
        for target in ["portable","dispatch"]:
            exe = cls.dir/target
            sp.run([RILL,"build",ROOT/"apps/base64.rill","--target",target,"-o",exe],check=True)
            cls.apps.append(exe)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_round_trip(self):
        rng = random.Random(64)
        for n in (0,1,2,3,7,47,48,55,56,57,58,63,64,72,73,76,77,114,115,58367,58368,58369,117003):
            data = rng.randbytes(n)
            encoded = base64.b64encode(data)
            for w in (0,1,7,76,97):
                expected = encoded if not w else b"".join(encoded[i:i+w]+b"\n" for i in range(0,len(encoded),w))
                for app in self.apps:
                    out = execute(app,"--wrap="+str(w),data=data)
                    self.assertEqual((out.returncode,out.stdout),(0,expected),(n,w,app))
                    back = execute(app,"-d",data=expected)
                    self.assertEqual((back.returncode,back.stdout),(0,data),(n,w,app))

    def test_cli(self):
        path = self.dir/"input file"
        path.write_bytes(b"hello world")
        for app in self.apps:
            self.assertEqual(execute(app,path,"-w0").stdout,b"aGVsbG8gd29ybGQ=")
            self.assertEqual(execute(app,"-di","-",data=b"aGVs bG8=!?").stdout,b"hello")
            self.assertIn(b"Usage",execute(app,"--help").stdout)
            self.assertIn(b"rill64",execute(app,"--version").stdout)
            for args in [("-w","-1"),("-w","2x"),("-w",),("--bad",),(path,path),(self.dir/"missing",)]:
                self.assertEqual(execute(app,*args).returncode,1)
            if Path("/dev/full").exists():
                with open("/dev/full","wb") as stream:
                    status=sp.run([app,path],stdout=stream,stderr=sp.PIPE,timeout=5)
                    self.assertEqual(status.returncode,1)

    @unittest.skipUnless(shutil.which("base64"),"requires GNU Base64")
    def test_invalid_prefixes(self):
        if b"9.12" not in execute("base64","--version").stdout:
            self.skipTest("Unpadded decoding behavior targets coreutils 9.12")
        fixtures = [b"",b"A",b"YQ",b"YQ=",b"YQ==",b"YQ=\n=",b"AA==AA==",b"AB==",
                    b"YQ==\x00",b"YQ=\r=",b"=AAA",b"AAAA!",b"YQ==Yg==",b"AAA",b"AAA=",b"YB"]
        fixtures += [b"A"*n+b"!AA=" for n in (63,64,65,75,76,77,58366,58367,58368,58369)]
        for inp in fixtures:
            for option in ("-d","-di"):
                ref = execute("base64",option,data=inp)
                for app in self.apps:
                    x = execute(app,option,data=inp)
                    self.assertEqual((x.stdout,x.returncode),(ref.stdout,ref.returncode))

    @unittest.skipUnless(Path("/usr/include/SDL3/SDL.h").exists(),"requires SDL3")
    def test_skylark(self):
        app = self.dir/"skylark"
        sp.run([RILL,"build",ROOT/"apps/skylark.rill","-o",app],check=True)
        p = execute(app,"--test",env={**os.environ,"SDL_VIDEODRIVER":"dummy"})
        self.assertEqual(p.returncode,0,p.stderr)
        img = execute(app,"--snapshot",check=True).stdout
        self.assertEqual(len(img),480*270*4)
        self.assertEqual(hashlib.sha256(img).digest(),hashlib.sha256(execute(app,"--snapshot").stdout).digest())
        self.assertEqual(hashlib.sha256(img).hexdigest(),
                         "8d4b34557bcf542c493ce622a9292dd6fd8ecbf3ceeebe645060c796b79cd479")
        self.assertGreater(len(set(img)),100)

    @unittest.skipUnless(Path("/usr/include/SDL3/SDL.h").exists(),"requires SDL3")
    def test_hills(self):
        # Includes the rare max-height ridge at t=151864 missed by the replay.
        from bench.sky.hills import run
        self.assertEqual(run(ROOT/"apps/skylark.rill"),51)


class Features(unittest.TestCase):
    def test_source_forms(self):
        for file in ("apps/base64.rill","apps/skylark.rill","examples/kernels.rill"):
            src = (ROOT/file).read_bytes()
            full = execute(RILL,"expand","-",data=src,check=True).stdout
            compact = execute(RILL,"compact","-",data=full,check=True).stdout
            self.assertLess(len(compact),len(full))
            reference=execute(RILL,"c","-",data=src,check=True).stdout
            self.assertEqual(execute(RILL,"c","-",data=compact,check=True).stdout,reference)

    def test_signed_and_inference(self):
        program = """def main():
    a:i32 = 2147483647
    a += 1
    print(a)
    x:i64 = -7
    print(x//3)
    print(x%3)
    b:u16 = 65535
    print(b*b)
    f = buffer(32)
    g = slice(f,2,6)
    g[1] = 87
    i = 0
    while True:
        i += 1
        if i < 3: continue
        break
    print(f[i])
    return 0
"""
        self.assertEqual(execute(RILL,"run","-",data=program.encode(),check=True).stdout,
                         b"-2147483648\n-2\n-1\n1\n87\n")

    def test_vectors(self):
        program = """def main():
    f = buffer(64)
    x = lanes("00",1)
    y = perm(x,lanes("3f",1))
    z = bits(y,lanes("0008101820283038"))
    put(f,0,z)
    write(f,0,64)
    put(f,0,pair16(pair8(x,lanes("4001")),lanes("00100100")))
    write(f,0,64)
    return 0
"""
        expect = bytes([63,*range(63)])+b"".join(
            ((a<<18)|((a+1)<<12)|((a+2)<<6)|(a+3)).to_bytes(4,"little") for a in range(0,64,4))
        for target in ("portable","dispatch"):
            self.assertEqual(execute(RILL,"run","-","--target",target,data=program.encode(),check=True).stdout,expect)

    def test_rejections(self):
        for p in ["def escape() -> buf: return buffer(2)",
                  "def main():\n    a = buffer(8)\n    a = buffer(9)\n    return 0",
                  "def main():\n    x = lanes('qq')\n    return 0",
                  "def main():\n    break\n    return 0"]:
            result=execute(RILL,"check","-","--json",data=p.encode())
            self.assertEqual(result.returncode,1)
            self.assertIn(b'"error"',result.stderr)


if __name__=="__main__":
    unittest.main()
