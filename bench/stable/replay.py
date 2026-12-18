"""Run from the 2.0 checkout. Pass the path to the alpha 11 launcher."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

here = Path(__file__).resolve().parent
root = here.parents[1]
tools = [Path(sys.argv[1]).resolve(),root/"rill"]
versions = [sp.check_output([r,"--version"],text=True).strip() for r in tools]
if versions != ["RillASM 2.0.0-alpha.11","RillASM 2.0.0"]:
    raise SystemExit(versions)
report = {}
for src in ("answer.ra","astra.rk","sol.rk"):
    app = src.endswith(".ra")
    task,guide = ("brief.txt","APP.md") if app else ("kernel.txt","SKILL.md")
    texts = [(here/task).read_text(),(root/"skills/rillasm"/guide).read_text().rstrip(),(here/src).read_text()]
    js = """const t=require('js-tiktoken'),x=JSON.parse(require('fs').readFileSync(0,'utf8'));
    for (const n of ['o200k_base','cl100k_base']) {
      const e=t.getEncoding(n); console.log(JSON.stringify(x.map(s=>e.encode(s).length)));
    }"""
    counts = sp.check_output(["node","-e",js],input=json.dumps(texts),text=True)
    report[src] = dict(zip(("o200k","cl100k"),map(json.loads,counts.splitlines())))
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        args = (["app",here/"caller.ra",here/src,"--emit","exe"] if app else ["obj",here/src])
        for v in versions:
            report[src][v] = dict(build_ms=[],run_ms=[])
        for i in range(7):
            for j in ((1,0) if i%2 else (0,1)):
                row=report[src][versions[j]]
                output=d/("test" if app else "unit.o")
                output.unlink(missing_ok=True)
                t=time.perf_counter_ns()
                sp.run([tools[j],*args,"-o",output],check=True,cwd=d,timeout=30)
                build=(time.perf_counter_ns()-t)/1e6
                buf=output.read_bytes()
                row.update(bytes=len(buf),sha256=hashlib.sha256(buf).hexdigest())
                if not app:
                    sp.run([tools[j],"header",here/src,"-o","api.h"],cwd=d,check=True)
                    sp.run(["gcc","-O2","-I.",here/"oracle.c",output,"-o","test"],cwd=d,check=True)
                t=time.perf_counter_ns()
                result=sp.run([d/"test"])
                elapsed=(time.perf_counter_ns()-t)/1e6
                if result.returncode != (2 if app and j==0 else 0):
                    raise SystemExit((src,versions[j],result.returncode))
                row.update(exit=result.returncode)
                if i:
                    row["build_ms"].append(build)
                    row["run_ms"].append(elapsed)
print(json.dumps(report,indent=2))
