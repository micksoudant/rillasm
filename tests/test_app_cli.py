"""Application CLI, host compiler validation, and safe multi-input outputs."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"


class ApplicationCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="rill app ")
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        (self.d/"main.ra").write_text("pub main():i32=7;")
        (self.d/"add.ra").write_text("pub add(i32 a,b):i32=a+b;")
        (self.d/"math.rk").write_text("twice x=x+x")

    def cli(self,*args,status=0,env=None):
        p = sp.run([RILL,"app",*args],cwd=self.d,text=True,capture_output=True,
                   timeout=15,env=env)
        self.assertEqual(p.returncode,status,p)
        return p

    def test_native(self):
        self.assertEqual(self.cli("main.ra").stdout,"ok\n")
        self.assertTrue(json.loads(self.cli("--json","main.ra").stdout)["ok"])
        self.assertIn("stdint.h",self.cli("add.ra","--emit","c").stdout)
        self.assertIn("add",self.cli("--emit","asm","add.ra").stdout)
        self.cli("add.ra","--emit","obj","-o","add.o")
        self.assertGreater((self.d/"add.o").stat().st_size,0)
        (self.d/"main.ra").write_text("pub main():i32=add(one_twice(3),1);")
        for files in (("math.rk","add.ra","main.ra"),("add.ra","math.rk","main.ra"),
                      ("add.ra","main.ra","math.rk")):
            with self.subTest(files=files):
                self.cli(*files,"--emit","exe","-o","program")
                self.assertEqual(sp.run([self.d/"program"],timeout=5).returncode,7)

    @unittest.skipUnless(shutil.which("clang"),"requires Clang")
    def test_wasm(self):
        if b"wasm32" not in sp.check_output(["clang","--print-targets"]):
            self.skipTest("Clang lacks wasm32 support")
        self.cli("--target","wasm32","add.ra","--emit","obj","-o","add.o")
        self.assertEqual((self.d/"add.o").read_bytes()[:4],b"\0asm")

    def test_usage(self):
        self.assertIn("FILE.ra",self.cli("--help").stdout)
        for args in ((),("math.rk",),("main.ra","-"),("main.ra","x.c"),
                     ("main.ra","--emit","obj"),("main.ra","--emit","exe"),
                     ("main.ra","--target","wasm32","--emit","exe","-o","bad"),
                     ("main.ra","--emit","run"),("main.ra","--target","unknown"),
                     ("main.ra","-o","first","-o","second")):
            with self.subTest(args=args):
                error = json.loads(self.cli(*args,"--json",status=2).stderr)["error"]
                self.assertEqual(error["code"],"E_USAGE")

    def test_invalid_inputs(self):
        p = self.cli("main.ra","missing.ra","--json",status=1)
        self.assertEqual(json.loads(p.stderr)["error"]["file"],"missing.ra")
        for src,code in (("twice x=x","E_DUP"),("broken","E_DECL")):
            (self.d/"extra.rk").write_text(src)
            p = self.cli("math.rk","main.ra","extra.rk","--json",status=1)
            error = json.loads(p.stderr)["error"]
            self.assertEqual((error["code"],error["file"]),(code,"extra.rk"))
        for src in ("pub main():i32=missing(1);","pub f(i32 x):i32 { if(x) return 7; }",
                    'pub f():char* = "literal";',"pub f():i32* = 7;",
                    "pub f(i32* p):i32=p;","pub f(i32* p):u32* = p;"):
            (self.d/"main.ra").write_text("\n\n"+src)
            for mode in ("check","c"):
                with self.subTest(mode=mode,src=src):
                    p = self.cli("add.ra","main.ra","--emit",mode,"--json",status=1)
                    err = json.loads(p.stderr)["error"]
                    self.assertEqual((err["file"],err["line"]),("main.ra",3))
                    self.assertGreater(err["column"],0)
                    self.assertFalse(p.stdout)

    def test_protect_all_inputs(self):
        os.link(self.d/"math.rk",self.d/"hard")
        (self.d/"sym").symlink_to("main.ra")
        (self.d/"other").write_text("unrelated")
        (self.d/"out").symlink_to("other")
        for dest in ("add.ra","math.rk","main.ra","hard","sym","out"):
            with self.subTest(dest=dest):
                p = self.cli("add.ra","math.rk","main.ra","--emit","c","-o",dest,
                             "--json",status=1)
                self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_PATH")
        self.assertEqual((self.d/"math.rk").read_text(),"twice x=x+x")
        self.assertEqual((self.d/"other").read_text(),"unrelated")

    def test_replace_resolved_output(self):
        parent = self.d/"destination"
        (parent/"sub").mkdir(parents=True)
        (self.d/"alias").symlink_to(parent/"sub")
        for mode in ("c","asm","obj","exe"):
            (parent/"result").write_text("old")
            self.cli("main.ra","--emit",mode,"-o","alias/../result")
            self.assertNotEqual((parent/"result").read_bytes(),b"old")
            self.assertFalse((self.d/"result").exists())

    def test_failed_compiler(self):
        stub = self.d/"gcc"
        stub.write_text("""#!/bin/sh
echo "$@" >&2
while [ "$#" -gt 1 ]; do
    if [ "$1" = -o ] && [ "$2" != - ]; then
        echo partial > "$2"
        break
    fi
    shift
done
exit 1
""")
        stub.chmod(0o700)
        env = dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"])
        dest = self.d/"result"
        dest.write_text("saved")
        before = set(self.d.iterdir())
        for mode in ("check","c","obj","exe"):
            p = self.cli("main.ra","--emit",mode,"-o","result","--json",env=env,status=1)
            flags = json.loads(p.stderr)["error"]["message"].split()
            for flag in ("-std=c11","-ffp-contract=off","-fwrapv",
                         "-Werror","-Wreturn-type","-Wwrite-strings","-Wpointer-sign",
                         "-Wsequence-point"):
                self.assertIn(flag,flags)
            self.assertIn("-O0" if mode in ("check","c") else "-O3",flags)
            self.assertEqual(dest.read_text(),"saved")
            self.assertEqual(set(self.d.iterdir()),before)

    def test_check_without_lto(self):
        compiler = shutil.which("gcc")
        stub = self.d/"gcc"
        stub.write_text("""#!/bin/sh
for arg in "$@"; do
    if [ "$arg" = "-flto" ]; then
        echo "$LTO_ERROR" >&2
        exit 1
    fi
done
exec "$REAL_GCC" "$@"
""")
        stub.chmod(0o700)
        env = dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"],REAL_GCC=compiler)
        for message in ("unrecognized command-line option -flto",
                        "'-fno-fat-lto-objects' are supported only with linker plugin"):
            env["LTO_ERROR"]=message
            self.assertEqual(self.cli("main.ra",env=env).stdout,"ok\n")
        (self.d/"bad.ra").write_text("f(i32 x):i32{if(x)return x;}")
        for extra in (env,None):
            for mode in ("check","c"):
                p=self.cli("bad.ra","--emit",mode,"--json",status=1,env=extra)
                self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_CC")

    def test_batch(self):
        jobs = [["app","main.ra"],["app","--emit","c","add.ra"],
                ["app","--emit","c","add.ra","-o","add.c"]]
        p = sp.run([RILL,"batch"],input="".join(json.dumps(j)+"\n" for j in jobs),
                   text=True,cwd=self.d,capture_output=True,timeout=15)
        self.assertEqual(p.returncode,1,p)
        replies = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([r["ok"] for r in replies],[True,False,True])
        self.assertIn("stdint.h",(self.d/"add.c").read_text())
