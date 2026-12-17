import json
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        shutil.copytree(ROOT/"examples/projects/rollup",self.d,dirs_exist_ok=True)

    def cli(self,*args,src=""):
        return sp.run([RILL,*args],input=src,text=True,cwd=self.d,capture_output=True)

    def test_argument_order(self):
        (self.d/"lines.rill").write_text("@export\ndef add(z:u8,a:u64,b:i32)->u64:return a")
        # Header discovery must still work when the old caller no longer type checks.
        self.assertIn("E_ARITY",self.cli("check",".","--json").stderr)
        raw=json.loads(self.cli("symbols",".").stdout)
        symbols=json.loads(json.dumps(raw,sort_keys=True))["symbols"]
        self.assertEqual(symbols["main"]["order"],[])
        add=symbols["lines.add"]
        self.assertEqual(add["order"],["z","a","b"])
        self.assertEqual([add["args"][n] for n in add["order"]],["u8","u64","i32"])

    def test_project(self):
        self.assertEqual(json.loads(self.cli("test","--json").stdout)["passed"],3)
        p=self.d/"main.rill"
        src=p.read_text()
        p.write_text(src.replace("add(b)","add(4)"))
        self.assertIn("E_LITERAL",self.cli("check",".","--json").stderr)
        symbol=json.loads(self.cli("symbols","--name","add").stdout)["symbols"]["lines.add"]
        self.assertEqual(symbol["args"],{"b":"buf"})
        self.assertTrue(symbol["export"])
        self.assertIn("E_SYMBOL",self.cli("symbols","--name","absent").stderr)
        p.write_text(src.replace("n=0","n=1"))
        self.assertIn("E_TEST",self.cli("test","rill.json").stderr)
        self.assertIn("E_PATH",self.cli("asm",".","-o","rill.json").stderr)
        self.assertIn("E_PATH",self.cli("fmt",".","-o","lines.rill").stderr)

    def test_aliases_and_file_type(self):
        import os
        (self.d/"copy").hardlink_to(self.d/"rill.json")
        for path in ("copy","rill.json"):
            self.assertIn("E_PATH",self.cli("fmt","main.rill","-o",path).stderr)
        os.mkfifo(self.d/"stream.rill")
        (self.d/"rill.json").write_text('{"version":1,"entry":"stream.rill"}')
        self.assertIn("E_PROJECT",self.cli("check",".").stderr)

    def test_manifest(self):
        for config in [[],{},{"version":1,"entry":"../main.rill"},
                       {"version":1,"entry":"main.rill","tests":[{"stdout":1}]},
                       {"version":1,"entry":"main.rill","shell":"echo"}]:
            (self.d/"rill.json").write_text(json.dumps(config))
            self.assertIn("E_PROJECT",self.cli("test",".","--json").stderr)

    def test_format(self):
        src='# note\ndef main():\n n=4 # value\n print(n)\n return 0'
        formatted=self.cli("fmt","-",src=src).stdout
        self.assertIn("    n=4 # value",formatted)
        self.assertEqual(formatted,self.cli("fmt","-",src=formatted).stdout)
        self.assertEqual(self.cli("run","-",src=formatted).stdout,"4\n")
        text='def main():\n say("""text\n inside\n""")\n return 0'
        self.assertIn('text\n inside\n',self.cli("fmt","-",src=text).stdout)

    def test_cache(self):
        def build(status,target="x86-64"):
            p=self.cli("build",".","--cache","cache","--json","--target",target,"-o","cached")
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout)["cache"],status)
            p=self.cli("build",".","--target",target,"-o","fresh")
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual((self.d/"fresh").read_bytes(),(self.d/"cached").read_bytes())
        build("miss")
        build("hit")
        next((self.d/"cache").glob("*.asm")).write_text("corrupt")
        build("miss")
        build("miss","portable")
        entry=self.d/"main.rill"
        entry.write_text(entry.read_text().replace("n=0","n=4"))
        build("miss")
        dep=self.d/"lines.rill"
        dep.write_text(dep.read_text().replace("b,10","b,65"))
        build("miss")
        build("hit")
        self.assertEqual(sp.check_output([self.d/"cached"],input=b"AA\n"),b"6\n")
        dep.write_text(dep.read_text().replace("b:buf","b:u64"))
        self.assertIn("E_MISMATCH",self.cli("build",".","--cache","cache").stderr)

    def test_toolchain_key(self):
        import sys
        scripts=ROOT/"skills/rillasm/scripts"
        sys.path.insert(0,str(scripts))
        from reuse import fingerprint
        flags=["-S","-x","c","-","-o","-"]
        def key(*extra):
            return fingerprint("gcc",flags+list(extra),"x86-64",'#include "data.h"\nint x=V;',["body"])
        (self.d/"data.h").write_text("#define V 4")
        includes="-I"+str(self.d)
        one=key(includes)
        self.assertTrue(one)
        self.assertNotEqual(one,key(includes,"-O3"))
        (self.d/"data.h").write_text("#define V 5")
        self.assertNotEqual(one,key(includes))
