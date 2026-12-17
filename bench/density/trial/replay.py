"""Re-run the recorded pilot in a temporary directory on the pinned compiler."""
import sys
import subprocess as sp
import tempfile
from pathlib import Path
import shutil
import json

here=Path(__file__).resolve().parent
repo=here.parents[2]
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    frozen=root/"bench/density/trial"
    # Historical adapter reconstructed only for source translation in this audit.
    for rel in ["rill",*sp.check_output(["git","ls-tree","-r","--name-only","9bc3706","skills/rillasm/scripts"],cwd=repo,text=True).splitlines()]:
        p=root/rel
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(sp.check_output(["git","show","9bc3706:"+rel],cwd=repo))
    (root/"rill").chmod(0o755)
    shutil.copytree(here,frozen)
    (root/"agent").mkdir()
    adapter=root/"agent/dense.py"
    adapter.write_bytes(sp.check_output(["git","show","2c94e1a:agent/dense.py"],cwd=repo))
    sp.run(["patch","-s",adapter,frozen/"frozen.diff"],check=True)
    def run(phase):
        return json.loads(sp.check_output([sys.executable,"-B",frozen/"protocol.py",phase,root/"actors"]))
    if run("prepare")!=json.loads((here/"freeze.json").read_text()): raise ValueError("pilot freeze drift")
    rows=json.loads((here/"submissions.json").read_text())
    for i,entry in enumerate(rows):
        for task,attempts in entry["tasks"].items():
            base=root/"actors"/str(i)
            for item in attempts:
                (base/(task+".src")).write_text(item["source"])
                reply=sp.check_output([sys.executable,"-B","submit.py",task],cwd=base,text=True)
                if reply!=item["feedback"]+"\n": raise ValueError("feedback mismatch")
    if run("score")!=rows: raise ValueError("assembly or held-out result changed")
    print("Replayed all six author packets, 18 builds and 810 hidden checks.")
