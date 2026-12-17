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
