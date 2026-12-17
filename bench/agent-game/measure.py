"""Rebuild both host integrations in alternating order and time actual voyages."""
from pathlib import Path
import hashlib
import json
import platform
import shutil
import statistics
import subprocess as sp
import tempfile
import time

here = Path(__file__).resolve().parent
repo = here.parents[1]
game = repo/"demos/last-berth"
modes = ["object", "inline"]
results = {k: {"build_ms": [], "voyage_ns": []} for k in modes}


def run(*args):
    return sp.check_output(args, cwd=out, text=True).strip()


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)
    for name in ("rules.rk", "voyage.h"):
        shutil.copy((here if name=="voyage.h" else game)/name, out)
    shutil.copy(here/"replay.c", out)
    shutil.copy(here/"oracle.c", out)
    shutil.copy(here/"routes.c", out)
    for i in range(12):
        for mode in modes[::(-1 if i%2 else 1)]:
            link = []
            start = time.perf_counter_ns()
            if mode == "inline":
                run(repo/"rill", "header", "--inline", "rules.rk", "-o", "rules.h")
            else:
                run(repo/"rill", "header", "rules.rk", "-o", "rules.h")
                run(repo/"rill", "obj", "rules.rk", "-o", "rules.o")
                link = ["rules.o"]
            run("gcc", "-O3", "-std=c11", "-ffp-contract=off", "replay.c", *link, "-o", mode)
            results[mode]["build_ms"].append(round((time.perf_counter_ns()-start)/1e6, 3))
            if not i:
                run("gcc", "-O2", "-std=c11", "-ffp-contract=off", "oracle.c", *link, "-o", "oracle")
                run("gcc", "-O2", "-std=c11", "routes.c", *link, "-o", "routes")
                results[mode]["routes"] = run("./routes")
                trace = run("./oracle", "dump")+"\n"
                if trace != (here/"calls.csv").read_text():
                    raise RuntimeError("live trace changed")
                results[mode]["oracle"] = trace.splitlines()[-1]
            results[mode]["text_bytes"] = int(run("size", mode).splitlines()[1].split()[0])
            checksum, ns = run("./"+mode).split()
            if results[modes[0]].setdefault("checksum", checksum) != checksum:
                raise RuntimeError("replay mismatch")
            results[mode]["checksum"] = checksum
            results[mode]["voyage_ns"].append(float(ns))

    print(json.dumps(dict(source_sha256={f:hashlib.sha256((out/f).read_bytes()).hexdigest()
                          for f in ("voyage.h","rules.rk")}, machine=platform.machine(), gcc=run("gcc", "-dumpfullversion"),
                          samples=results, medians={k: {m: statistics.median(v[m]) for m in
                          ("build_ms", "voyage_ns")} for k, v in results.items()}), indent=2))
