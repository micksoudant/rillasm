"""Cross-check the matched tasks on AArch64 GCC with QEMU user emulation."""
from replay import CURRENT,HERE
from verify import SUPPORT,expected,hosts
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

rows = json.loads((HERE/"trials.json").read_text())["samples"]
refs = {}
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    for key,drafts in rows.items():
        if key[0] not in "ae":
            continue
        compiler = CURRENT if key.startswith("e") else Path(sys.argv[1]).resolve()
        task = key[1:-1]
        (p/"supplied.ra").write_text(SUPPORT[task])
        (p/"solution.ra").write_text(drafts[-1]["source"])
        (p/"host.c").write_text(hosts(task)[0])
        sp.run([compiler,"app","supplied.ra","solution.ra","--target","aarch64",
                "--emit","obj","-o","a.o"],cwd=d,check=True)
        sp.run(["aarch64-linux-gnu-gcc","-static","host.c","a.o","-o","run"],cwd=d,check=True)
        output = sp.check_output(["qemu-aarch64-static","./run"],cwd=d,timeout=10,text=True)
        actual = [tuple(map(int,line.split())) for line in output.splitlines()]
        if actual!=list(expected(task)):
            raise SystemExit(key+" mismatch")
        data = (p/"a.o").read_bytes()
        first = refs.setdefault(key[1:],data)
        print(key,len(data),"PASS","baseline" if key.startswith("a") else
              ("same" if first==data else "changed"))
