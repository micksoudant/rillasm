"""Cross-file streaming application regression with independent counter and raster logic."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from agent.dense import unpack
from language import parse
import build


class Heatmap(unittest.TestCase):
    def test_project(self):
        src=ROOT/"examples/projects/heatmap"
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"heatmap"
            for target in ("x86-64","portable","dispatch"):
                sp.run([ROOT/"rill","build",src/"main.rill","--target",target,"-o",exe],check=True)
                for data in (b"",b"\x01\x10\x02\x01",bytes(range(256))*257,
                             b"\xe7"*4095+b"\xfd\x00\x10"*31,bytes(range(255))*253):
                    expected=b"P5\n16 16\n255\n"+bytes(255-min(255,data.count(x*16+y))
                                                         for y in range(16) for x in range(16))
                    self.assertEqual(sp.check_output([exe],input=data),expected)

    def test_representations(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            equivalent=[]
            for row in json.loads((ROOT/"bench/heatmap/answers.json").read_text())[:3]:
                for f in ("main","view"):
                    text=row[f] if row["mode"]=="plain" else unpack(row[f],row["mode"])
                    (d/(f+".rill")).write_text(text)
                p=d/"main.rill"
                funcs=parse(p.read_text(),p)
                render=funcs["view.render"]
                self.assertEqual((render.export,render.args,render.ret),(True,{"h":"buf"},"void"))
                equivalent.append((build.header(funcs),build.assemble(funcs,"gcc","x86-64",4)[0]))
            self.assertEqual(len(set(equivalent)),1)
            for mode in ("ascii","han"):
                with self.assertRaises(ValueError):
                    unpack("from lib import U,aimport ,r;{=U(1)}",mode)
                with self.assertRaises(ValueError):
                    unpack("from lib import U\n{"+("=0" if mode=="ascii" else "回0")+"}",mode)
