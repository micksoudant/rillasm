"""Measure whether the shorter stream guide changed generated program speed."""
from compare import HERE,compare,new
import json
from pathlib import Path
import os
import subprocess as sp
import tempfile

answers=json.loads((HERE/"trials.json").read_text())["samples"]
result={}
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    row=bytes(range(256))
    reps=16384
    Path("data").write_bytes(row*reps)
    for task in ("clip","power"):
        if task=="clip":
            expected=bytes(max(x-50,0) for x in row)*reps
        else:
            expected=f"{sum(x*x for x in row if x>187)*reps}\n".encode()
        for model in ("1","2"):
            key=task+model
            cmds=[]
            for arm in "bc":
                path=Path(arm+".rk")
                path.write_text(answers[arm+key][-1]["source"])
                cmd=[new,"build",path,"-o",arm]
                sp.run(cmd,check=True)
                with open("data","rb") as f:
                    assert sp.check_output(["./"+arm],stdin=f)==expected
                cmds.append(cmd)
            builds=compare(cmds,lambda out:out==b"",6)
            with open("data","rb") as f:
                runtime=compare([["./b"],["./c"]],lambda out:out==expected,10,f)
            result[key]=dict(build=builds,runtime=runtime)
print(json.dumps(result,indent=1))
