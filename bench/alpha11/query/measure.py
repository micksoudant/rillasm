"""Fresh Linux CLI commands in alternating order with identical output checks."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import time
from verify import check

here=Path(__file__).resolve().parent
roots=[Path(sys.argv[1]).resolve().parent,here.parents[2]]
trials=json.loads((here/"trials.json").read_text())
commands={
    "context":["context","quote","unit.ra"],
    "json":["context","quote","unit.ra","--json"],
    "symbols":["symbols","unit.ra"],
    "check":["unit.ra","helper.ra"],
    "obj":["unit.ra","helper.ra","--emit","obj","-o","unit.o"],
    "bad":["unit.ra","--json"]
}


def run(tool,cmd):
    start=time.perf_counter_ns()
    proc=sp.run([tool,"app",*commands[cmd]],cwd=p,capture_output=True,timeout=10)
    elapsed=(time.perf_counter_ns()-start)/1e6
    assert (proc.returncode!=0)==(cmd=="bad")
    out=proc.stdout+proc.stderr
    if cmd=="obj":
        out=(p/"unit.o").read_bytes()
    return out,round(elapsed,4)


with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    tools=[]
    for i,root in enumerate(roots):
        dst=p/str(i)
        shutil.copytree(root/"compiler",dst/"compiler",ignore=shutil.ignore_patterns("__pycache__"))
        tools.append(shutil.copy2(root/"rill",dst/"rill"))
    for name,row in trials.items():
        task=row["task"]
        source=row["source"]
        (p/"unit.ra").write_text((here/(task+".ra")).read_text())
        for tool in tools:
            answer=check(tool,task,source)
            assert answer+"\n"==row["reply"]=="PASS\n",name
            context=sp.check_output([tool,"app","context","quote" if task=="rate" else "readDiff",
                                     "unit.ra"],cwd=p,text=True)
            assert context==row["context"]
            (p/"helper.ra").write_text(source)
            result=run(tool,"obj")[0]
            if tool==tools[0]:
                ref=result
            else:
                assert result==ref
    (p/"unit.ra").write_text((here/"rate.ra").read_text())
    (p/"helper.ra").write_text(trials["baserate1"]["source"])
    for mode in ("bare","prepared"):
        if mode=="prepared":
            for tool in tools:
                sp.run([tool,"prepare"],cwd=p,check=True)
        for cmd in commands:
            ref=run(tools[0],cmd)[0]
            assert run(tools[1],cmd)[0]==ref
            for pair in range(10):
                for i in ((0,1) if pair%2==0 else (1,0)):
                    data,elapsed=run(tools[i],cmd)
                    assert data==ref
                    print(mode,cmd,pair,i,elapsed,hashlib.sha256(data).hexdigest()[:16],flush=True)
