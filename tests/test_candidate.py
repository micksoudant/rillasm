"""Cross-check the packaged examples, registry and 1.x candidate interface."""
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class Candidate(unittest.TestCase):
    def test_signatures(self):
        actual=sp.check_output([sys.executable,"-B",ROOT/"tools/library.py"])
        self.assertEqual(actual,(ROOT/"skills/rillasm/references/signatures.txt").read_bytes())

    def test_registered_calls(self):
        # Exercise every listed positional shape together, without running any effects.
        ref=ROOT/"skills/rillasm/references/signatures.txt"
        entries=ref.read_text().split("\n\n")[1].splitlines()
        self.assertEqual(len(entries),73)
        src=["def main():"," b=buffer(256)"," v=splat(0)"]
        for i,line in enumerate(entries):
            call,result=line.split("->")
            name,args=call[:-1].split("(")
            literal='"'+"x"*64+'"' if name=="ascii64" else '"af"'
            sample={"buf":"b","v64":"v","text":'"x"',"text-literal":literal}
            values=[sample.get(k,"1") for k in args.split(",") if k and k!="..."]
            assign="" if result=="void" else f"ans{i}:{result}="
            src.append(f" {assign}{name}({','.join(values)})")
        src.append(" return 0")
        p=sp.run([RILL,"check","-"],input="\n".join(src),text=True,capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_abi(self):
        self.exercise("x86-64" if platform.machine()=="x86_64" else "portable","gcc",[])

    def test_arm(self):
        if platform.machine()=="aarch64":
            return self.exercise("aarch64","gcc",[])
        runner=shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")
        if not runner or not shutil.which("aarch64-linux-gnu-gcc"):
            self.skipTest("requires cross GCC and QEMU")
        self.exercise("aarch64","aarch64-linux-gnu-gcc",[runner])

    def exercise(self,target,cc,run):
        folder=ROOT/"examples/abi"
        src=folder/"library.rill"
        with tempfile.TemporaryDirectory() as tmp:
            sp.run([RILL,"header",src,"-o","library.h"],cwd=tmp,check=True)
            sp.run([RILL,"asm",src,"--target",target,"-o","library.s"],cwd=tmp,check=True)
            sp.run([cc,"-std=c11","-I.",folder/"caller.c","library.s","-o","verify",
                    *(["-static"] if run else [])],cwd=tmp,check=True)
            sp.run([*run,"./verify"],cwd=tmp,check=True)
