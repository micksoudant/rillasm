"""Launcher preparation must be optional, content-checked and isolated."""
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Startup(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="compiler path ")
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.tool=self.d/"checkout"
        self.tool.mkdir()
        shutil.copytree(ROOT/"compiler",self.tool/"compiler",ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(ROOT/"rill",self.tool/"rill")
        (self.d/"link").symlink_to(self.tool/"rill")
        self.cache=self.tool/"compiler/__pycache__"
        (self.d/"x.rk").write_text(":=255-x")

    def test_isolated_cache(self):
        # The invoking directory must not shadow the entry point, dependencies
        # or prepare command even when PYTHONPATH points at it.
        for mod in ("cli","compileall","core"):
            (self.d/(mod+".py")).write_text("raise RuntimeError('untrusted module')\n")
        env=dict(os.environ,PYTHONPATH=str(self.d))
        def call(*args):
            return sp.check_output(["./link",*args],cwd=self.d,env=env,timeout=10)
        before=call("asm","x.rk")
        self.assertFalse(self.cache.exists())
        self.assertEqual(call("prepare"),b"")
        self.assertEqual(call("asm","x.rk"),before)
        cached={p:p.read_bytes() for p in self.cache.glob("*.pyc")}
        self.assertTrue(any(p.name.startswith("cli.") for p in cached))
        # Change content while preserving byte length and mtime. A timestamp
        # cache could miss both the entry point and parser changes.
        def edit(path,old,new):
            file=self.tool/"compiler"/path
            stat=file.stat()
            text=file.read_bytes()
            self.assertIn(old,text)
            file.write_bytes(text.replace(old,new))
            self.assertEqual(file.stat().st_size,stat.st_size)
            os.utime(file,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        edit("cli.py",b"2.0.0-alpha.11",b"2.0.0-alpha.12")
        self.assertIn(b"2.0.0-alpha.12",call("--version"))
        edit("core.py",b'rill_',b'test_')
        self.assertIn(b"test_main",call("header","x.rk"))
        self.assertEqual({p:p.read_bytes() for p in self.cache.glob("*.pyc")},cached)

    def test_atomic_build(self):
        # Preserve the output path's actual parent when following symlink/..
        # and clean the staging area after both success and failure.
        sub=self.d/"other"/"sub"
        sub.mkdir(parents=True)
        (self.d/"alias").symlink_to(sub)
        dest=self.d/"other"/"result"
        dest.write_text("original")
        cmd=["./link","build","x.rk","-o","alias/../result"]
        # A failed linker can leave both the executable and extra scratch files.
        stub=self.d/"ld"
        stub.write_text("""#!/bin/sh
while [ "$#" -gt 1 ]; do
    if [ "$1" = -o ]; then
        : > "$2"
        : > "$2.tmp"
        break
    fi
    shift
done
echo 'deliberate failure' >&2
exit 1
""")
        stub.chmod(0o700)
        (self.d/"gcc").symlink_to(stub)  # Hosts using the C runtime.
        env=dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"])
        p=sp.run(cmd,cwd=self.d,env=env,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,1)
        self.assertIn(b"deliberate failure",p.stderr)
        self.assertEqual(dest.read_text(),"original")
        self.assertEqual(set(dest.parent.iterdir()),{dest,sub})
        sp.run(cmd,cwd=self.d,check=True,timeout=10)
        self.assertEqual(sp.check_output([dest],input=b"\x00\xff"),b"\xff\x00")
        self.assertEqual(set(dest.parent.iterdir()),{dest,sub})
        self.assertFalse((self.d/"result").exists())
