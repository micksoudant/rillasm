"""Names and string data cannot enable optional libraries."""
import json
from pathlib import Path
import platform
import shutil
import subprocess as sp
import tempfile
import unittest

RILL=Path(__file__).resolve().parents[1]/"rill"


def cli(cmd,source,*args,ok=True):
    return sp.run([RILL,cmd,"-",*args],input=source.encode(),capture_output=True,check=ok)


class Dependencies(unittest.TestCase):
    def test_collisions(self):
        names=["rl_window","rl_present","rl_keys","rl_ticks","rl_waitns","rl_utf8",
               "rl_rows32","rill_priv_mulhi","strlen","strcmp","rv_count","RV_FAST","RV_MASK_FAST","RV_CONST"]
        src="".join(f"def foo_{k}(x)->u64:return x\n" for k in names)+"def main():return 0"
        c=cli("c",src,"--target","dispatch").stdout
        for marker in (b"<SDL3",b"static int rl_argc",b"RL_SIMD",b"__int128",b"wide_rill_",
                       b"void rl_rows32",b"uint64_t rill_priv_mulhi"):
            self.assertNotIn(marker,c)
        self.assertIn(b"rl_rows32(rl_buf",cli("c","def f(b:buf):fill32(b,0,1,1,1,1)").stdout)
        self.assertIn(b"uint64_t rill_priv_mulhi",cli("c","def f(a)->u64:return mulhi(a,a)").stdout)

    def test_graphics(self):
        for stmt in ('window("x",1,1,1)','present(b)','print(keys())','print(ticks())','waitns(1)'):
            src=f"def main():b=buffer(4);{stmt};return 0"
            self.assertIn(b"#include <SDL3/SDL.h>",cli("c",src).stdout)
            if platform.machine()=="x86_64":
                r=cli("build",src,"--target","aarch64","--json",ok=False)
                self.assertEqual(json.loads(r.stderr)["error"]["code"],"E_TARGET")

    def test_cross_link(self):
        src="""def foo_rl_window(a:buf)->u64:return len(a)
def foo_SDL_bar()->u32:return 0
def main():
 b=buffer(1)
 print(foo_rl_window(b))
 say("SDL_Init")
 return foo_SDL_bar()
"""
        self.assertNotIn(b"#include <SDL3",cli("c",src).stdout)
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"app"
            for target,run in [("x86-64",[]),("aarch64",["qemu-aarch64-static"])]:
                if run and not (shutil.which("aarch64-linux-gnu-gcc") and shutil.which(run[0])): continue
                cli("build",src,"--target",target,"-o",exe)
                self.assertEqual(sp.check_output([*run,exe]),b"1\nSDL_Init")
