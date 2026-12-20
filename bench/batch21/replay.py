"""Run trusted reviewed submissions with the unmodified v2.0.0 launcher."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
from statistics import median
import tempfile
from time import perf_counter_ns as clock

from counts import HERE, mode, source


def stats(xs):
    mid = median(xs)
    return [mid,median(abs(x-mid) for x in xs)]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(folder,key,hashes):
    for name in ("x.o","y.o","step0.o","step1.o","step2.o","step3.o","step4.o"):
        (folder/name).unlink(missing_ok=True)
    start = clock()
    with sp.Popen(["python3","-B","timed.py",mode(key)],cwd=folder,
                  stdout=sp.PIPE,text=True) as child:
        _,status,usage = os.wait4(child.pid,0)
        elapsed = (clock()-start)/1e6
        child.returncode = os.waitstatus_to_exitcode(status)
        assert not child.returncode
        times = list(map(float,child.stdout.read().split()))
    assert [digest(folder/f"step{i}.o") for i in range(5)]==hashes
    return dict(total_ms=elapsed,clean_requests_ms=sum(times[:2]),edits_ms=sum(times[2:]),
                peak_kib=usage.ru_maxrss,requests_ms=times)


def main():
    final = os.environ.get("CLIENT")
    launcher = Path(os.environ["RILL"]).resolve()
    keys = list("ABCDEFGH")
    results = dict(affinity=sorted(os.sched_getaffinity(0)), python=platform.python_version(),
                   gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
                   cpu=next(s for s in Path("/proc/cpuinfo").read_text().splitlines()
                            if s.startswith("model name")), rounds=[],samples={k:[] for k in keys},
                   version=sp.check_output([launcher,"--version"],text=True).strip())
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        hashes = results["sha256"] = []
        sizes = results["bytes"] = []
        for value in (3,5,7,9,2):
            (root/"ref.rk").write_text(f"rise(x):u16->u64=x*{value}\n")
            sp.run([launcher,"obj","ref.rk","-o","ref.o"],cwd=root,check=True)
            hashes.append(digest(root/"ref.o"))
            sizes.append((root/"ref.o").stat().st_size)
            sp.run(["gcc","-O2",HERE/"caller.c","ref.o","-o","check"],cwd=root,check=True)
            sp.run(["./check",str(value)],cwd=root,check=True)
        for key in keys:
            folder = root/key
            folder.mkdir()
            if final:
                shutil.copy(launcher,folder/"rill")
                shutil.copytree(launcher.parent/"compiler",folder/"compiler",
                                ignore=shutil.ignore_patterns("__pycache__"))
            else:
                (folder/"rill").symlink_to(launcher)
            for name in ("oracle.py","caller.c","rillbuild.py","timed.py"):
                shutil.copy(HERE/name,folder)
            if final:
                shutil.copy(final,folder/"rillbuild.py")
                results["client_sha256"] = digest(folder/"rillbuild.py")
            (folder/"draft.py").write_text(source(key))
            sp.run(["python3","-B","oracle.py",mode(key)],cwd=folder,check=True,timeout=20)
        for i in range(-1,8):
            pivot = i//2
            order = keys[pivot:]+keys[:pivot]
            if i%2:
                order.reverse()
            results["rounds"].append(order)
            for key in order:
                row = measure(root/key,key,hashes)
                if i>=0:
                    results["samples"][key].append(row)
    results["median_mad"] = {key:{k:stats([r[k] for r in rows]) for k in rows[0]
                                   if k!="requests_ms"} for key,rows in results["samples"].items()}
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
