"""Regression cases for CLI errors encountered before and during project repair."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

RILL=Path(__file__).resolve().parents[1]/"rill"
RAW=[sys.executable,"-S","-B",RILL.parent/"skills/rillasm/scripts/rill.py"]


class Diagnostics(unittest.TestCase):
    def test_usage_before_read(self):
        for command,flags in [
            ("check",["--name","x"]), ("check",["--name=x"]), ("check",["--cache","cache"]),
            ("check",["--args","--json"]), ("test",["--args"]), ("test",["-o","out"]),
            ("run",["--output=out"]), ("check",["--backend","auto"]), ("fmt",["--unroll","4"]),
            ("header",["--target","aarch64"]), ("symbols",["--name",""]), ("build",["-o",""]),
            ("asm",["--brief"]), ("asm",["--sizes","1"]), ("check",["--emit-best","x"]),
            ("tune",["--sizes","10,12","--emit-best","out"]), ("tune",["--sizes",""]),
            ("tune",["--sizes","1,0"]), ("tune",["--sizes","a"]), ("tune",["--sizes","4194305"]),
            ("check",["--target","bad"]), ("check",["--unknown"]),
        ]:
            with self.subTest(command=command,flags=flags):
                p=sp.run([RILL,command,"missing.rill","--json",*flags],capture_output=True)
                self.assertEqual((p.returncode,p.stdout),(2,b""),p.stderr)
                result=json.loads(p.stderr)
                e=result["error"]
                self.assertEqual((result["schema"],result["ok"],e["file"],e["code"]),(1,False,"<cli>","E_USAGE"))
                self.assertTrue(e["hint"])
                self.assertEqual((e["line"],e["column"],e["end_line"],e["end_column"]),(1,1,1,1))

    def test_app_owns_arguments(self):
        src=b"def main():say(arg(1));say(arg(2));return 17"
        p=sp.run([RILL,"run","-","--json","--args","--json","--cache"],input=src,capture_output=True)
        self.assertEqual((p.returncode,p.stdout,p.stderr),(17,b"--json--cache",b""))
        p=sp.run([RILL,"run","-","--args","--json"],input=b"?",capture_output=True)
        self.assertEqual(p.returncode,1)
        self.assertIn(b"E_SYNTAX",p.stderr)
        self.assertFalse(p.stderr.startswith(b"{"))

    def test_verbatim_suffix(self):
        src=b"def main():say(arg(1));say(arg(2));say(arg(3));say(arg(4));return 17"
        for args in (["a","--","b",""],["--","--json","--args","--help"]):
            p=sp.run([RILL,"run","-","--json","--args",*args],input=src,capture_output=True)
            self.assertEqual((p.returncode,p.stdout,p.stderr),(17,"".join(args).encode(),b""))

    def test_utf8_outputs(self):
        # Latin-1 encoding these two characters silently produces valid, different UTF-8.
        value="\u00c3\u00a9".encode()
        raw=b'def main():say("'+value+b'");return 0\n'
        env=dict(os.environ,PYTHONIOENCODING="latin-1",PYTHONUTF8="0",LC_ALL="C",PYTHONCOERCECLOCALE="0")
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"result.rill"
            for cmd in ("compact","expand","fmt"):
                with self.subTest(cmd=cmd):
                    result=sp.check_output([*RAW,cmd,"-"],input=raw,env=env)
                    self.assertEqual(sp.check_output([RILL,"run","-"],input=result),value)
                    sp.run([*RAW,cmd,"-","-o",out],input=raw,check=True,env=env)
                    self.assertEqual(result,out.read_bytes())

    def test_dense_utf8_streams(self):
        cmd=[sys.executable,"-B",RILL.parent/"agent/dense.py"]
        env=dict(os.environ,PYTHONIOENCODING="latin-1")
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"input.rill"
            src.write_bytes('def main():say("汉");return 0'.encode())
            packed=sp.check_output([*cmd,"pack",src,"--mode","han"],env=env)
            dense=Path(d)/"sample.rd"
            dense.write_bytes(packed)
            plain=sp.check_output([*cmd,"unpack",dense,"--mode","han"],env=env)
            self.assertEqual(sp.check_output([RILL,"run","-"],input=plain),"汉".encode())

    def test_strict_stdin(self):
        env=dict(os.environ,PYTHONIOENCODING="latin-1")
        for raw,code in [(b"# bad \xff\ndef main(): return 0","E_INPUT"),
                         ('def main():\r say("é");print(oops)\r'.encode(),"E_UNKNOWN")]:
            p=sp.run([*RAW,"check","-","--json"],input=raw,env=env,capture_output=True)
            self.assertEqual(p.returncode,1,p.stdout)
            err=json.loads(p.stderr)["error"]
            self.assertEqual((err["file"],err["code"]),("-",code))
            if code=="E_UNKNOWN":
                self.assertEqual((err["line"],err["column"]),(2,17))

    def test_manifest_validation_before_build(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,"main.rill").write_text("def main():return 0")
            for raw in ['{"version":2,"version":1,"entry":"main.rill"}',
                        '{"version":1,"entry":"main.rill","tests":[{"stdout":"x","stdout":""}]}',
                        *[json.dumps(dict(version=1,entry="main.rill",tests=[dict(stdout="",**x)]))
                          for x in (dict(stdin="\ud800"),dict(args=["\udfff"]))]]:
                Path(d,"rill.json").write_text(raw)
                p=sp.run([RILL,"check",".","--json"],cwd=d,capture_output=True)
                self.assertEqual(p.returncode,1,p.stdout)
                self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_PROJECT")
