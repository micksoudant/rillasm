import json
from pathlib import Path
import random
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class Projects(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def cli(self,src,cmd="check",*args):
        (self.root/"app.rill").write_text(src)
        return sp.run([RILL,cmd,"app.rill","--json",*args],capture_output=True,text=True,cwd=self.root)

    def error(self,src,code):
        p=self.cli(src)
        self.assertEqual(p.returncode,1,p)
        e=json.loads(p.stderr)["error"]
        self.assertEqual(e["code"],code)
        return e

    def test_graph(self):
        dep=self.root/"lib.rill"
        dep.write_text("N=5\ndef private(x)->u64: return x+N\n@export\ndef f(x)->u64: return private(x)")
        (self.root/"mid.rill").write_text("from lib import f\n@export\ndef g(x)->u64: return f(x)*2")
        src="from lib import f\nfrom mid import g\nN=4\ndef private(x)->u64: return x+N\ndef main(): print(g(f(private(1)))); return 0"
        self.assertEqual(self.cli(src,"run").stdout,"30\n")
        data=json.loads(self.cli(src).stdout)
        self.assertEqual(len(data["files"]),3)
        self.assertIsNone(data["functions"]["lib.f"]["abi"])
        self.assertNotIn("lib",self.cli(src,"header").stdout)
        self.assertIn("E_PATH",self.cli(src,"asm","-o","lib.rill").stderr)
        for snippet,code in [
            ("from lib import *","E_EXPORT"),("from lib import private","E_EXPORT"),
            ("from lib import f,f","E_DUP"),("from lib import f\ndef f(): return","E_DUP"),
            ("from lib import f\ndef main(): print(private(1)); return 0","E_CALL"),
            ("from .lib import f","E_IMPORT"),("from lib.path import f","E_IMPORT"),
            ("from gone import x","E_IMPORT"),("def chunks(): return","E_NAME")]:
            self.error(snippet,code)
        (self.root/"link.rill").symlink_to(dep)
        self.error("from link import f","E_IMPORT")
        dep.write_text("from app import g")
        self.error(src,"E_CYCLE")

    def test_dispatch(self):
        (self.root/"lib.rill").write_text("@export\ndef F(x)->u64: return x+1")
        src="from lib import F\ndef main(): print(F(wide())); return 0"
        self.assertEqual(self.cli(src,"run","--target","dispatch").returncode,0)
        self.error("from lib import F\nF=42","E_DUP")

    def test_spans(self):
        src='BIG=300\n@export\ndef main2(): say("é💡"); x:u8=BIG; return'
        (self.root/"lib.rill").write_text(src)
        e=self.error("from lib import main2","E_LITERAL")
        self.assertEqual((e["line"],e["column"],e["end_column"]),(3,30,33))
        self.assertEqual(Path(e["file"]).name,"lib.rill")
        e=self.error('def main(): say("é💡"); x:u8=0; x /= 2; return 0',"E_OP")
        self.assertEqual(e["column"],32)
        self.error(r'def main(): say("\q"); print(missing); return 0',"E_SYNTAX")

    def test_rounding(self):
        p=self.cli("def main(): x:f32=1.000000059604644775390625; print(x); return 0","run")
        self.assertEqual(p.stdout,"1\n")

        p=self.cli("def main(): x:f32=9007199791611905; print(x); return 0","run")
        self.assertEqual(p.stdout,"9007200328482816\n")

    def test_c_path_lifetime(self):
        src="def openpath(p:text): source(p)\ndef nextbyte()->u64: b=buffer(1); n=read(b); return n"
        for cmd,file in [("asm","lib.s"),("header","lib.h")]:
            self.assertEqual(self.cli(src,cmd,"-o",file).returncode,0)
        (self.root/"call.c").write_text("""#include "lib.h"
int main(void){ char p[]="."; rill_openpath(p); p[0]='X'; return rill_nextbyte(); }""")
        sp.run(["gcc","call.c","lib.s"],cwd=self.root,check=True)
        p=sp.run(["./a.out"],cwd=self.root,capture_output=True)
        self.assertIn(b"rill: .:",p.stderr)

    def test_netpbm(self):
        rng=random.Random(44)
        for tag,ref in [("transpose",["pamflip","-transpose"]),("life",["pbmlife"])]:
            import shutil
            if not shutil.which(ref[0]): self.skipTest("requires Netpbm")
            exe=self.root/tag
            sp.run([RILL,"build",ROOT/f"examples/projects/{tag}.rill","-o",exe],check=True)
            for w,h in [(1,1),(17,4),(64,33),(121,128)]:
                data=(f"P6\n# test\n{w} {h}\n255\n".encode()+rng.randbytes(w*h*3)
                      if tag=="transpose" else f"P4\n{w} {h}\n".encode()+rng.randbytes(((w+7)//8)*h))
                self.assertEqual(sp.check_output([exe],input=data),sp.check_output(ref,input=data))
