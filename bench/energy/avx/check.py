"""Reassemble variants and validate archived statistics and inputs."""
import json
import subprocess as sp
from pathlib import Path
import tempfile

from run import BASE, HERE, DEMO, FILES, PROGRAMS, digest, driver, objects, tokens
from statistics import median


def verify_rows(rows,keys,count):
    if set(rows)!=set(keys):
        raise ValueError("unexpected programs")
    for k,row in rows.items():
        samples=row["samples"]
        mid=median(samples)
        mad=median(abs(x-mid) for x in samples)
        if len(samples)!=count or min(samples)<=0 or (mid,mad)!=(row["median"],row["mad"]):
            raise ValueError((k,count))


def validate(d):
    app=driver(d)
    # Restore the measured dispatcher. kernels() still compares live assembly.
    rev="ac549d50b5a2da4fcafabee2c82579673527188f"
    dispatcher=app.parent/"compiler/emit.py"
    dispatcher.write_bytes(sp.check_output(["git","show",rev+":compiler/emit.py"],cwd=HERE))
    code=objects(d,app)
    files={p.name:digest((dispatcher if p.name=="emit.py" else p).read_bytes()) for p in FILES}
    source={**dict.fromkeys(PROGRAMS,DEMO.read_text()),"rust_avx":(HERE/"avx.rs").read_text()}
    counts=tokens(source)
    previous=json.loads((HERE.parent/"streams.json").read_text())["run_ms"]
    old=json.loads((HERE.parent/"loops.json").read_text())
    if code["assembly"]["sse2"]!=old["assembly"]["direct"]:
        raise ValueError("SSE2 control changed")
    if len(set(code["assembly"].values()))!=8:
        raise ValueError("expected eight distinct kernels")
    for seed,stem in ((6201,"result"),(6202,"repeat")):
        report=json.loads((HERE/(stem+".json")).read_text())
        if report["baseline"]!=BASE or report["order_seed"]!=seed or report["sources"]!=files:
            raise ValueError("changed compiler, seed or source")
        if counts!=report["tokens"] or any(report[k]!=v for k,v in code.items()):
            raise ValueError("changed tokens, assembly or size")
        if report["ns_per_call"].keys()!=old["ns_per_call"].keys():
            raise ValueError("changed kernel sizes")
        for rows in report["ns_per_call"].values():
            verify_rows(rows,code["assembly"],24)
        verify_rows(report["build_ms"],source,9)
        if previous.keys()!=report["run_ms"].keys():
            raise ValueError("changed input sizes")
        for n,row in report["run_ms"].items():
            if any(row[k]!=previous[n][k] for k in ("input","expected")):
                raise ValueError(f"{n} input or answer changed")
            verify_rows(row["timings"],source,15)
        print(stem,"sources, assembly, text sizes, input controls, tokens and statistics verified")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        validate(Path(tmp).resolve())
