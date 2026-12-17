"""Reproduce the exact trial with the original adapter in isolation, then check current behavior."""
from pathlib import Path
import json
import shutil
import subprocess as sp
import sys
import tempfile
from study import check
here=Path(__file__).resolve().parent
repo=here.parents[1]
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    data=sp.check_output(["git","archive","8d2e95f","skills/rillasm/scripts","rill","agent/dense.py"],cwd=repo)
    sp.run(["tar","-xf","-","-C",t],input=data,check=True)
    sp.run(["patch","-s","-p1","-i",here/"adapter.diff"],cwd=t,check=True)
    frozen=t/"bench/heatmap"
    shutil.copytree(here,frozen)
    for name,prefix in [("study",""),("short","short-")]:
        script=frozen/(name+".py")
        answers=json.loads((frozen/(prefix+"answers.json")).read_text())
        if json.loads(sp.check_output([sys.executable,"-B",script,"replay"]))!=answers:
            raise ValueError("draft replay mismatch")
        start=t/name
        initial=sp.check_output([sys.executable,"-B",script,"prepare",start])
        if prefix and initial!=(frozen/"short-freeze.txt").read_bytes():
            raise ValueError("follow-up packet drift")
        counts=sp.check_output(["node",frozen/(prefix+"count.cjs"),start])
        if json.loads(counts)!=json.loads((frozen/(prefix+"results.json")).read_text()):
            raise ValueError("token count mismatch")
        for row in answers:
            if row["mode"] in ("rust","go"): continue
            for arm in [False,True]:
                result=check(row,arm)
                if result["passed"]!=34: raise ValueError("draft regression")
        print(name,len(answers),"drafts, original hashes, current functional checks and token counts passed")
