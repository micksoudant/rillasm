"""Isolate the compiler effect by replaying the same compact source on both versions."""
from replay import CURRENT,HERE
from verify import SUPPORT,expected,hosts
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

rows = json.loads((HERE/"trials.json").read_text())["samples"]
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    for key,drafts in rows.items():
        if not key.startswith("e"):
            continue
        task = key[1:-1]
        host,js = hosts(task)
        want = list(expected(task))
        (p/"host.c").write_text(host)
        (p/"supplied.ra").write_text(SUPPORT[task])
        (p/"solution.ra").write_text(drafts[-1]["source"])
        for compiler in (Path(sys.argv[1]).resolve(),CURRENT):
            sp.run([compiler,"app","supplied.ra","solution.ra","--emit","obj","-o","n.o",
                    "--also-wasm","w.o"],cwd=d,check=True)
            sp.run(["gcc","host.c","n.o","-o","native"],cwd=d,check=True)
            sp.run(["wasm-ld","--no-entry","--export-all","w.o","-o","w.wasm"],cwd=d,check=True)
            failures = []
            for cmd in (["./native"],["node","-e",js]):
                got = sp.check_output(cmd,cwd=d,text=True,timeout=10)
                values = [tuple(map(int,line.split())) for line in got.splitlines()]
                failures.append(sum(a!=b for a,b in zip(want,values,strict=True)))
            print(key,"candidate" if compiler==CURRENT else "baseline",len(want),*failures)
            if compiler==CURRENT and any(failures):
                raise SystemExit("incorrect ordered call")
