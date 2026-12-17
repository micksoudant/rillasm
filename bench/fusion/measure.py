"""Linux x86-64. Run from the checkout with taskset -c 8 python3 -B bench/fusion/measure.py."""
from hashlib import sha256
import codecs
import json
import os
from pathlib import Path
from statistics import median
import subprocess as sp
from tempfile import TemporaryDirectory

from fuse import assemble, checks, compose, parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEMOS = [ROOT/"demos"/name for name in ("posterize.rk", "rot13.rk")]


def run(stages, expected, backend):
    if len(stages) not in (2, 3):
        raise ValueError("This caller supports two or three stages")
    assembly = {}
    timings = {}
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name, fn in [*zip(("first", "second", "third"), stages),
                         ("fused", compose(stages))]:
            code = assemble([fn._replace(name="main")], "x86-64", backend, 4)
            if backend == "direct":
                loop = code.split(".Lbyte_loop:")[1].split("jb .Lbyte_loop")[0]
                if loop.count("[rdi + rcx]") != 1 or loop.count("[rsi + rcx]") != 1:
                    raise AssertionError("Unexpected SSE2 load/store pattern")
            assembly[name] = sha256(code.encode()).hexdigest()
            (d/f"{name}.s").write_text(code.replace("rill_main", name))
        sp.run(["gcc", "-O2", "-std=c11", f"-DSTAGES={len(stages)}", HERE/"caller.c",
                *sorted(d.glob("*.s")), "-o", d/"run"], check=True)
        for line in sp.check_output([d/"run"], input=expected, timeout=60).splitlines():
            n, variant, reps, ns = map(int, line.split())
            rows = timings.setdefault(n, {})
            entry = rows.setdefault(("separate", "fused")[variant],
                                    dict(iterations=reps, batch_ns=[]))
            entry["batch_ns"].append(ns)
    for rows in timings.values():
        for entry in rows.values():
            xs = [n/entry["iterations"] for n in entry["batch_ns"]]
            entry["median_ns"] = m = median(xs)
            entry["mad_ns"] = median(abs(x-m) for x in xs)
        rows["speedup"] = rows["separate"]["median_ns"]/rows["fused"]["median_ns"]
    return dict(assembly=assembly, timings=timings)


def measure():
    checks()
    cases = {f.name: f for f in parse((HERE/"cases.rk").read_text())}
    for demo in DEMOS:
        cases[demo.stem], = parse(demo.read_text())
    values = bytes(range(256))
    tasks = [
        (["negative", "posterize"], bytes((255-x)//64*85 for x in values)),
        (["lower", "redact"], values.lower().translate(bytes.maketrans(b"0123456789", b"#"*10))),
        (["rot13", "lower"], codecs.encode(values.decode("latin1"), "rot13").encode("latin1").lower()),
        (["pairs", "quads", "nibbles"], bytes(int(f"{x:08b}"[::-1], 2) for x in values)),
    ]
    report = dict(affinity=sorted(os.sched_getaffinity(0)), target="x86-64",
                  compiler=sp.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
                  sources={p.name: sha256(p.read_bytes()).hexdigest()
                           for p in (*DEMOS, HERE/"cases.rk", HERE/"caller.c", HERE/"fuse.py",
                                     HERE/"measure.py", ROOT/"compiler/core.py",
                                     ROOT/"compiler/bytes_x86.py", ROOT/"compiler/emit.py")},
                  tasks={})
    for names, reference in tasks:
        report["tasks"]["+".join(names)] = {
            backend: run([cases[name] for name in names], reference, backend)
            for backend in ("direct", "gcc")}
    return report


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
