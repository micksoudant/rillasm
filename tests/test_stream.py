"""Public stream commands, batch isolation and native fallback."""
import json
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class Stream(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"t.rk").write_text(":=255-x")
            jobs=[["build","t.rk","-o","app"], ["check","-"], ["run","t.rk"],
                  ["check","absent"], {}, ["asm","t.rk"], ["check","t.rk","--json"]]
            p=sp.run([RILL,"batch"],cwd=d,input="".join(json.dumps(j)+"\n" for j in jobs),
                     capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,1)
            self.assertEqual(p.stderr,"")
            rows=[json.loads(line) for line in p.stdout.splitlines()]
            self.assertEqual([r["ok"] for r in rows],[True,False,False,False,False,False,True])
            self.assertIn("main",rows[-1]["abi"])
            self.assertEqual(sp.check_output([d/"app"],input=b"ABC"),bytes([190,189,188]))

    def test_implicit(self):
        def header(text):
            return sp.check_output([RILL,"header","-"],text=True,input=text)
        self.assertEqual(header("  :=x^3"),header("main(x,!out):u8:=x^3"))
        for bad in (":=z",":=out",":=x\n:=x","main(x,!o):u8:=x\n:=0",":=256"):
            self.assertEqual(sp.run([RILL,"check","-"],input=bad,text=True,capture_output=True).returncode,1)

    @unittest.skipUnless(platform.machine()=="x86_64","x86-64 SSE2")
    def test_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            data=bytes(range(256))*1025
            for src,expected in [(":=x<<x",bytes((x<<(x&7))&255 for x in data)),
                                 (":=x^15",bytes(x^15 for x in data))]:
                (d/"app.rk").write_text(src)
                for backend in ("auto","gcc","direct"):
                    p=sp.run([RILL,"run","app.rk","--backend",backend],cwd=d,
                             input=data,capture_output=True,timeout=10)
                    if backend=="direct" and "<<" in src:
                        self.assertIn(b"E_DIRECT",p.stderr)
                        self.assertNotEqual(p.returncode,0)
                    else:
                        self.assertEqual(p.returncode,0,p.stderr)
                        self.assertEqual(p.stdout,expected)

    def test_divisors(self):
        data=bytes(range(256))
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for k in (1,2,4,8,16,19,64,127,128,255):
                (d/"t").write_text(f":=x/{k}*3+x%{k}")
                out=sp.check_output([RILL,"run","t"],cwd=d,input=data)
                self.assertEqual(out,bytes((x//k*3+x%k)&255 for x in data))
            for expr in ("x/0","x%0","x/x","x%(1+1)","x/256"):
                p=sp.run([RILL,"check","-"],input=":="+expr,text=True,capture_output=True)
                self.assertEqual(p.returncode,1)
            for op,power in (("/","x>>5"),("%","x&31")):
                def asm(body,backend="direct"):
                    return sp.run([RILL,"asm","-","--target","avx2","--backend",backend],
                                  input="f x="+body,text=True,capture_output=True)
                self.assertEqual(asm("x"+op+"32").stdout,asm(power).stdout)
                self.assertIn("E_DIRECT",asm("x"+op+"3").stderr)
                self.assertEqual(asm("x"+op+"3","auto").returncode,0)
