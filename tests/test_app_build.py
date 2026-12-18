"""Public CLI regression cases for paired outputs, reuse and fast iteration."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"


class ApplicationBuild(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="rill multi ")
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.src = self.d/"add.ra"
        self.src.write_text("pub add(i32 x,y):i32=x+y;")
        (self.d/"run.ra").write_text("pub main():i32=add(2,3);")
        self.paths = [self.d/name for name in ("app.o","app.s","receipt")]
        self.build = ["add.ra","run.ra","--emit","obj","-o","app.o","--save-asm","app.s"]
        self.reuse = [*self.build,"--reuse","receipt"]

    def cli(self,*args,ok=True,env=None):
        p = sp.run([RILL,"app",*args,"--json"],cwd=self.d,text=True,
                   capture_output=True,timeout=20,env=env)
        if ok:
            self.assertEqual(p.returncode,0,p)
        else:
            self.assertIn(p.returncode,(1,2),p)
            return json.loads(p.stderr)["error"]["code"]

    def stamp(self):
        return [(p.stat().st_ino,p.stat().st_mtime_ns) for p in self.paths]

    def test_native(self):
        for extra in ([],["--dev"]):
            self.cli(*self.build,*extra)
            self.cli("add.ra","run.ra","--emit","asm","-o","solo.s",*extra)
            self.assertEqual((self.d/"solo.s").read_bytes(),self.paths[1].read_bytes())
            sp.run(["gcc","app.o","-o","prog"],cwd=self.d,check=True)
            self.assertEqual(sp.run(["./prog"],cwd=self.d,timeout=3).returncode,5)
            self.cli("add.ra","run.ra","--emit","exe","-o","direct",*extra)
            self.assertEqual(sp.run(["./direct"],cwd=self.d,timeout=3).returncode,5)

    def test_unchanged_and_invalidated(self):
        self.cli(*self.reuse)
        first = self.stamp()
        self.cli(*self.reuse)
        self.assertEqual(first,self.stamp())
        for args in (["run.ra","add.ra",*self.reuse[2:]],self.reuse,
                     [*self.reuse,"--dev"],self.reuse):
            old = self.paths[-1].read_bytes()
            self.cli(*args)
            self.assertNotEqual(old,self.paths[-1].read_bytes())
        stamp = self.src.stat()
        old = self.paths[0].read_bytes()
        self.src.write_text("pub add(i32 x,y):i32=x-y;")
        os.utime(self.src,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
        self.cli(*self.reuse)
        self.assertNotEqual(old,self.paths[0].read_bytes())
        for f in self.paths[:2]:
            valid = f.read_bytes()
            f.write_bytes(b"partial")
            self.cli(*self.reuse)
            self.assertEqual(f.read_bytes(),valid)
        self.paths[0].unlink()
        self.cli(*self.reuse)
        self.assertTrue(self.paths[0].is_file())
        old = self.stamp()
        self.src.write_text("broken(){i32 a[2];a[2]=1;}")
        self.cli(*self.reuse,ok=False)
        self.assertEqual(old,self.stamp())

    def test_header_and_toolchain(self):
        inc = self.d/"include"
        inc.mkdir()
        h = inc/"stdint.h"
        h.write_text("#include_next <stdint.h>\n")
        env = dict(os.environ,CPATH=str(inc))
        self.cli(*self.reuse,env=env)
        old = self.stamp()
        h.write_text("#error Check the actual headers\n")
        self.assertEqual(self.cli(*self.reuse,env=env,ok=False),"E_CC")
        self.assertEqual(old,self.stamp())
        h.write_text("#include_next <stdint.h>\n")
        fake = self.d/"gcc"
        env.update(PATH=str(self.d)+os.pathsep+env["PATH"],REAL_CC=shutil.which("gcc"))
        fake.write_text('#!/bin/sh\nexec "$REAL_CC" "$@"\n')
        fake.chmod(0o700)
        self.cli(*self.reuse,env=env)
        old = self.stamp()
        self.cli(*self.reuse,env=env)
        self.assertEqual(old,self.stamp())
        fake.write_text(fake.read_text()+"# replaced\n")
        self.cli(*self.reuse,env=env)
        self.assertNotEqual(old,self.stamp())

    def test_aliases_and_usage(self):
        for name in ("add.ra","app.o","app.s"):
            self.assertEqual(self.cli(*self.build,"--reuse",name,ok=False),"E_PATH")
        (self.d/"z").mkdir()
        for name in ("z/../app.o","run.ra"):
            self.assertEqual(self.cli(*self.build[:-1],name,ok=False),"E_PATH")
        (self.d/"app.o").write_bytes(b"unrelated")
        os.link(self.paths[0],self.paths[1])
        self.assertEqual(self.cli(*self.build,ok=False),"E_PATH")
        self.paths[1].unlink()
        self.paths[-1].write_bytes(b"other")
        self.assertEqual(self.cli(*self.reuse,ok=False),"E_PATH")
        self.assertEqual(self.paths[-1].read_bytes(),b"other")
        for extra in (["--dev"],["--save-asm","a.s"],["--reuse","rec"],
                      ["--dev","--dev"],[*self.build[2:],"--target","wasm32"]):
            self.assertEqual(self.cli("add.ra",*extra,ok=False),"E_USAGE")

    def test_failed_assembly(self):
        self.cli(*self.reuse)
        old = self.stamp()
        stub = self.d/"gcc"
        stub.write_text("""#!/bin/sh
for arg in "$@"; do
    if [ "$arg" = assembler ]; then exit 1; fi
done
exec "$REAL_CC" "$@"
""")
        stub.chmod(0o700)
        env = dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"],
                   REAL_CC=shutil.which("gcc"))
        before = set(self.d.iterdir())
        self.assertEqual(self.cli(*self.reuse,ok=False,env=env),"E_CC")
        self.assertEqual(old,self.stamp())
        self.assertEqual(before,set(self.d.iterdir()))

    @unittest.skipUnless(shutil.which("aarch64-linux-gnu-gcc"),"requires cross GCC")
    def test_cross_build(self):
        self.cli(*self.reuse,"--target","aarch64")
        self.assertIn(b"AArch64",sp.check_output(["readelf","-h",self.paths[0]],
                                                  env=dict(os.environ,LC_ALL="C")))

    @unittest.skipUnless(shutil.which("clang"),"requires Clang")
    def test_wasm(self):
        if b"wasm32" not in sp.check_output(["clang","--print-targets"]):
            self.skipTest("Clang lacks wasm32 support")
        args = [*self.build[:6],"--target","wasm32","--dev","--reuse","receipt"]
        self.cli(*args)
        old = self.paths[0].stat().st_mtime_ns
        self.cli(*args)
        self.assertEqual(self.paths[0].stat().st_mtime_ns,old)
        self.assertEqual(self.paths[0].read_bytes()[:4],b"\x00asm")

    def test_changing_dependencies(self):
        h = self.d/"stdint.h"
        h.write_text("#include_next <stdint.h>\n")
        stub = self.d/"gcc"
        stub.write_text("""#!/bin/sh
for arg in "$@"; do
    if [ "$arg" = "-S" ]; then echo 'int change;' >>stdint.h; fi
done
exec "$REAL_CC" "$@"
""")
        stub.chmod(0o700)
        env = dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"],
                   CPATH=str(self.d),REAL_CC=shutil.which("gcc"))
        self.assertEqual(self.cli(*self.reuse,ok=False,env=env),"E_CHANGED")
        self.assertFalse(any(f.exists() for f in self.paths))

    def test_queries_cli_and_batch(self):
        tasks = [["app","symbols","run.ra","add.ra"],
                 ["app","context","main","run.ra","add.ra"],
                 ["app","context","missing","add.ra"]]
        p = sp.run([RILL,"batch"],input="".join(json.dumps(a)+"\n" for a in tasks),
                   cwd=self.d,text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,1)
        syms,ctx,err = map(json.loads,p.stdout.splitlines())
        self.assertEqual([r["name"] for r in syms["symbols"]],["main","add"])
        self.assertEqual(ctx["dependencies"][0]["name"],"add")
        self.assertEqual(err["error"]["code"],"E_SYMBOL")
        self.cli("context","main","add","run.ra","add.ra","-o","packet")
        data = json.loads((self.d/"packet").read_text())
        self.assertEqual(len(data["targets"]),2)
        self.assertEqual(self.cli("symbols","add.ra","--emit","asm",ok=False),"E_USAGE")
        self.assertEqual(self.cli("context","add.ra",ok=False),"E_USAGE")

    def test_failed_publication_rolls_back(self):
        self.cli(*self.build)
        old = [p.read_bytes() for p in self.paths[:2]]
        self.src.write_text("pub add(i32 x,y):i32=x-y;")
        # A non-existent directory component fails the final rename.
        self.cli(*self.build,"--reuse","missing/../record",ok=False)
        self.assertEqual(old,[p.read_bytes() for p in self.paths[:2]])
        self.assertFalse((self.d/"record").exists())

    def test_paired_paths(self):
        for args in (["add.ra"],[*self.build,"--target","wasm32"],
                     [*self.build,"--also-wasm","duplicate"]):
            self.assertEqual(self.cli(*args,"--also-wasm","web.o",ok=False),"E_USAGE")
        os.link(self.src,self.d/"hard")
        for path in ("app.o","./app.s","receipt","hard","run.ra"):
            self.assertEqual(self.cli(*self.reuse,"--also-wasm",path,ok=False),"E_PATH")
        self.assertFalse(any(f.exists() for f in self.paths))

    def test_paired_failure(self):
        self.cli(*self.reuse)
        web = self.d/"web.o"
        web.write_bytes(b"old")
        self.paths.append(web)
        clang = self.d/"clang"
        clang.write_text("""#!/bin/sh
for last in "$@"; do
    if [ "$last" = "-E" ]; then exit 0; fi
done
echo partial > "$last"
echo 'run.ra:1:3: error: wasm failure' >&2
exit 1
""")
        clang.chmod(0o700)
        old = self.stamp()
        before = set(self.d.iterdir())
        env = dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"])
        self.assertEqual(self.cli(*self.reuse,"--also-wasm","web.o",env=env,ok=False),"E_CC")
        self.assertEqual(self.stamp(),old)
        self.assertEqual(web.read_bytes(),b"old")
        self.assertEqual(set(self.d.iterdir()),before)

    @unittest.skipUnless(shutil.which("clang"),"requires Clang")
    def test_two_targets(self):
        if b"wasm32" not in sp.check_output(["clang","--print-targets"]):
            self.skipTest("Clang lacks wasm32 support")
        web = self.d/"web.o"
        self.paths.append(web)
        args = [*self.reuse,"--also-wasm","web.o"]
        for flags in ([],["--dev"]):
            self.cli(*args,*flags)
            old = self.stamp()
            self.cli(*args,*flags)
            self.assertEqual(self.stamp(),old)
            for target,out in (("portable",self.paths[0]),("wasm32",web)):
                self.cli(*self.build[:5],"solo.o","--target",target,*flags)
                self.assertEqual(out.read_bytes(),(self.d/"solo.o").read_bytes())
            saved = web.read_bytes()
            web.write_bytes(b"partial")
            self.cli(*args,*flags)
            self.assertEqual(web.read_bytes(),saved)
        # A change in the wasm preprocessor alone invalidates the pair.
        env = dict(os.environ,CPATH=str(self.d))
        h = self.d/"stdint.h"
        h.write_text("#include_next <stdint.h>\n")
        self.cli(*args,env=env)
        old = self.stamp()
        h.write_text(h.read_text()+"#ifdef __wasm__\nint extra;\n#endif\n")
        self.cli(*args,env=env)
        self.assertNotEqual(self.stamp(),old)
        task = ["app",*self.build[:6],"--also-wasm","batch.o"]
        sp.run([RILL,"batch"],input=json.dumps(task)+"\n",text=True,cwd=self.d,
               capture_output=True,check=True,timeout=15)
        self.assertEqual((self.d/"batch.o").read_bytes()[:4],b"\0asm")

    def test_worker_failure_in_batch(self):
        # Exercise the JSON protocol even if a thread cannot be created.
        script = """
import cli,threading,sys
def fail(self):
    raise RuntimeError("no threads")
threading.Thread.start = fail
sys.exit(cli.main(["batch"]))
"""
        tasks = [["app",*self.build,"--also-wasm","web.o"],["app","add.ra"]]
        import sys
        env = dict(os.environ,PYTHONPATH=str(RILL.parent/"compiler"))
        p = sp.run([sys.executable,"-B","-c",script],env=env,cwd=self.d,
                   input="".join(json.dumps(a)+"\n" for a in tasks),
                   text=True,capture_output=True,timeout=10)
        error,ok = map(json.loads,p.stdout.splitlines())
        self.assertEqual(error["error"]["code"],"E_TOOLCHAIN")
        self.assertTrue(ok["ok"])
        self.assertFalse(any(f.exists() for f in self.paths))
