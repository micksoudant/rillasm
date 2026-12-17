"""End-to-end count of stdin bytes over 127. Run with an executable TMPDIR."""
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/"peers"))
from compare import GO, RUST, digest, setup, stats, tokens

DEMO = ROOT/"demos/count.rk"
FILES = {"rill":DEMO, "gcc":DEMO, "rust":HERE/"count.rs", "sse2":HERE/"sse2.rs",
         "go":HERE/"count.go", "packed":HERE/"packed.go"}
SIZES = (0, 65537, 8*1024**2+37, 64*1024**2+37)
DATA_SEED = 217
ALL = bytes(range(256))*257
CHECKS = (b"", b"\x7f", b"\x80", b"\xff"*256, b"\x80"*65536, b"\x7f\x80"*65537+b"\xff")


def answer(data):
    hits = data.translate(bytes(128)+bytes([1])*128).count(b"\x01")
    return f"{hits}\n".encode()


def sources():
    files = [ROOT/"rill", HERE/"measure.py", HERE.parent/"peers/compare.py",
             *sorted((ROOT/"compiler").glob("*")), *FILES.values()]
    return {str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in files if p.is_file()}


def series(rng, rounds, action):
    rows = {k:[] for k in FILES}
    for i in range(rounds+1):
        keys = list(rows)
        rng.shuffle(keys)
        for key in keys:
            elapsed = action(key,i)
            if i:
                rows[key].append(elapsed/1e6)
    return {k:stats(xs) for k,xs in rows.items()}


def measure(d, seed):
    report = setup()
    # setup() describes the archived peer comparison. We compile this checkout.
    del report["revision"]
    src = {k:p.read_text() for k,p in FILES.items()}
    report.update(order_seed=seed, data_seed=DATA_SEED, sources=sources(), tokens=tokens(src),
                  binary_bytes={}, run_ms={})
    rng = random.Random(seed)
    programs = {}
    default = sp.check_output([ROOT/"rill","asm",DEMO])
    direct = sp.check_output([ROOT/"rill","asm",DEMO,"--backend","direct"])
    if default!=direct:
        raise ValueError("Default assembly differs from direct")
    report["assembly"] = dict(rill=digest(default), gcc=digest(
        sp.check_output([ROOT/"rill","asm",DEMO,"--backend","gcc"])))

    def build(key,i):
        folder = d/f"{key}-{i}"
        folder.mkdir()
        path = folder/FILES[key].name
        app = folder/"app"
        rill = path.suffix==".rk"
        path.write_text(src[key]+("\n"*i if rill else f"// build {i}\n"))
        if rill:
            cmd = [ROOT/"rill","build",path,"-o",app]
            if key=="gcc":
                cmd.extend(["--backend","gcc"])
        elif path.suffix==".go":
            cmd = [*GO,"-o",app,path]
        else:
            cmd = [*RUST,path,"-o",app]
        start = perf_counter_ns()
        sp.run(cmd,check=True,cwd=folder)
        elapsed = perf_counter_ns()-start
        if sp.check_output([app],input=ALL)!=answer(ALL):
            raise ValueError((key,i))
        programs[key] = app
        report["binary_bytes"][key] = app.stat().st_size
        return elapsed

    report["build_ms"] = series(rng,9,build)
    for key,app in programs.items():
        for data in CHECKS:
            if sp.check_output([app],input=data)!=answer(data):
                raise ValueError((key,len(data)))
    data = random.Random(DATA_SEED).randbytes(max(SIZES))
    for n in SIZES:
        path = d/"data"
        path.write_bytes(data[:n])
        expected = answer(data[:n])
        dest = d/"output"

        def run(key,i):
            with path.open("rb") as f, dest.open("wb") as out:
                start = perf_counter_ns()
                sp.run([programs[key]],stdin=f,stdout=out,check=True)
                elapsed = perf_counter_ns()-start
            if dest.read_bytes()!=expected:
                raise ValueError((key,n,i))
            return elapsed

        report["run_ms"][str(n)] = dict(input=digest(data[:n]),expected=expected.decode(),
                                        timings=series(rng,15,run))
    if sources()!=report["sources"]:
        raise ValueError("Sources changed during timing")
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve(),int(sys.argv[1])),indent=2))
