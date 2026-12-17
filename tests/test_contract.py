import json
from pathlib import Path
import subprocess
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"


def cli(*args, src="", cwd=None):
    return subprocess.run([RILL,*args],input=src,text=True,capture_output=True,cwd=cwd)


class Contract(unittest.TestCase):
    def test_positions(self):
        for token in ("?","missing"):
            p=cli("check","-","--json",src=f'def main(): say("é💡"); print({token})')
            data=json.loads(p.stderr)
            e=data["error"]
            self.assertEqual((data["schema"],e["file"],e["column"],e["end_column"]),(1,"-",30,30+len(token)))
        p=cli("check","-","--target","bad","--json")
        self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_USAGE")
        self.assertEqual(p.returncode,2)

    def test_interface(self):
        src="def hidden(v:v64)->v64: return v\ndef twice(n)->u64: return n*2"
        funcs=json.loads(cli("check","-","--json",src=src).stdout)["functions"]
        self.assertEqual(funcs["hidden"],dict(abi=None,kernel=False,visibility="internal"))
        header=cli("header","-",src=src).stdout
        self.assertNotIn("hidden",header)
        self.assertIn(funcs["twice"]["abi"]+";",header)
        with tempfile.TemporaryDirectory() as d:
            Path(d,"lib.h").write_text(header)
            Path(d,"lib.s").write_text(cli("asm","-",src=src).stdout)
            Path(d,"call.c").write_text('#include "lib.h"\nint main(void){return rill_twice(21)!=42;}')
            subprocess.run(["gcc","call.c","lib.s"],cwd=d,check=True)
            subprocess.run(["./a.out"],cwd=d,check=True)

    def test_resolved_effects(self):
        src='def f()->u64: say("a"); emit("b"); digits(3); signed(4); return 0'
        self.assertEqual(cli("check","-",src=src).returncode,0)
        for k in ("save16","emit"):
            p=cli("check","-",src=f"def {k}(): return\ndef f()->u64: {k}(); return 0")
            self.assertIn("E_EFFECT",p.stderr)

    def test_output_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            src="def main(): return 0"
            path=Path(d,"a.rill")
            path.write_text(src)
            Path(d,"a.out").hardlink_to(path)
            for args in (("build","a.rill"),("asm","a.rill","-o","a.out")):
                self.assertIn("E_PATH",cli(*args,cwd=d).stderr)
                self.assertEqual(path.read_text(),src)

    def test_cross_target(self):
        import shutil
        import platform
        src="def main(): b=buffer(65); print(match(get(b,1),0)); return 0"
        p=cli("c","-","--target","aarch64",src=src)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertNotIn("immintrin",p.stdout)
        self.assertNotIn("#define RL_SIMD",p.stdout)
        if platform.machine()=="aarch64" or (shutil.which("aarch64-linux-gnu-gcc") and
                (shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64"))):
            p=cli("run","-","--target","aarch64",src=src)
            self.assertEqual(p.stdout,"18446744073709551615\n",p.stderr)
        elif not shutil.which("aarch64-linux-gnu-gcc"):
            p=cli("asm","-","--target","aarch64",src=src)
            self.assertIn("E_TOOLCHAIN",p.stderr)
