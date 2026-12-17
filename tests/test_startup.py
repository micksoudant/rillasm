"""The short CLI path must agree with the full parser, including unusual invocations."""
import contextlib
import io
import json
import os
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/rillasm/scripts"))
import rill


class Startup(unittest.TestCase):
    def test_parser(self):
        def read(fn,args):
            out,err=io.StringIO(),io.StringIO()
            with contextlib.redirect_stderr(err),contextlib.redirect_stdout(out):
                try:
                    return vars(fn(args))
                except SystemExit as exc:
                    return exc.code,out.getvalue(),err.getvalue()
        rng=random.Random(2465)
        flags=[["--apply","abcd"],["-q"],["--json"],["--backend","gcc"],["--unroll","2"],["--target","aarch64"],
               ["-o","out"],["--name","x"],["--cache","a b"],["--output","a.out"]]
        unusual=[["-o"],["--json","--target","none"],["--unroll","3"],["--version"],["--help"],
                 ["--args","--json","--name","b"],["--brief"],["-ox"],["--","-x"],["--target=native"],
                 ["--sizes","1,4"],["--unroll","04"],["--output","--json"],["--name","-"]]
        for cmd in rill.COMMANDS:
            for tail in unusual+[sum(rng.choices(flags,k=rng.randrange(9)),[]) for _ in range(20)]:
                args=[cmd,*rng.choice([[],["-"],["a b"],["f.rill"]]),*tail]
                self.assertEqual(read(rill.arguments,args),read(rill.full_args,args),args)

    def test_launch(self):
        with tempfile.TemporaryDirectory(prefix="rill launch ") as tmp:
            d=Path(tmp)
            (d/"rill").symlink_to(ROOT/"rill")
            # Only the launcher is on PATH. Resolve its nested symlink to the package.
            (d/"command").symlink_to("rill")
            source=b"def main(): return 0"
            for cmd in (["sh","rill"],["./rill"],["rill"],["./command"]):
                p=sp.run([*cmd,"check","-"],input=source,cwd=d,capture_output=True,
                         env=dict(os.environ,PYTHONSAFEPATH="1",PYTHONHOME="/nonexistent",PATH=str(d)+os.pathsep+os.environ["PATH"]))
                self.assertEqual((p.returncode,p.stdout),(0,b"OK: 1 functions, 0 kernels\n"),p.stderr)

    def test_toolchain_error(self):
        for cmd in ("asm","build"):
            p=sp.run([sys.executable,"-S","-B",rill.__file__,cmd,"-","--json"],
                     input=b"def main(): return 0",capture_output=True,env=dict(os.environ,PATH="/nonexistent"))
            self.assertEqual(p.returncode,1)
            self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_TOOLCHAIN")

    def test_state(self):
        from language import parse
        program=parse("def f(): n=1\ndef g(): x=2")
        self.assertIsNot(program["f"].inferred,program["g"].inferred)
        self.assertNotEqual(program["f"].inferred,program["g"].inferred)
        from lanes import Lane
        self.assertEqual(Lane("load","u32",value="x"),Lane("load","u32",(),"x"))
        self.assertNotEqual(Lane("load","u32",value="x"),Lane("load","u32",value="y"))
