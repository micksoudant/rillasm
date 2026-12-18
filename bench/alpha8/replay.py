"""Recheck final author submissions and compare the resulting native and wasm objects."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from verify import SUPPORT,check

HERE = Path(__file__).resolve().parent
CURRENT = HERE.parents[1]/"rill"


def objects(compiler,task,source):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        (path/"supplied.ra").write_text(SUPPORT[task])
        (path/"solution.ra").write_text(source)
        sp.run([compiler,"app","supplied.ra","solution.ra","--emit","obj","-o","n.o",
                "--also-wasm","w.o"],cwd=d,check=True,timeout=20)
        return tuple((path/file).read_bytes() for file in ("n.o","w.o"))


def main(baseline):
    rows = json.loads((HERE/"trials.json").read_text())["samples"]
    outputs = {}
    for key,drafts in rows.items():
        task = key[1:-1]
        compiler = baseline if key[0] in "ab" else CURRENT
        source = drafts[-1]["source"]
        for mode in ((),("--dev",)):
            result = check(compiler,task,source,mode)
            if result!="PASS":
                raise SystemExit(f"{key} {mode} {result}")
        outputs[key] = objects(compiler,task,source)
        if key.startswith("e"):
            original = outputs["a"+key[1:]]
            for target,a,b in zip(("native","wasm"),original,outputs[key]):
                print(key,target,len(a),len(b),"same" if a==b else "changed",
                      *(hashlib.sha256(data).hexdigest()[:16] for data in (a,b)))
    print(len(outputs),"final submissions passed at O1 and O3 on both targets")


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
