"""Measure the six verified recipient projects on one Linux CPU."""
import os
import platform
from statistics import median
from time import perf_counter_ns
from replay import (HERE, DATA, NAMES, Path, assess, command, drafts, ext,
                    hashlib, json, sp, tempfile)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(sid, folder, keys):
    maximum = 0
    for name in keys:
        obj = folder/(name+".o")
        obj.unlink(missing_ok=True)
        with sp.Popen(command(sid, name), cwd=folder) as child:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            if child.returncode:
                raise RuntimeError(child.args)
            maximum = max(maximum, usage.ru_maxrss)
    return maximum


def changed(sid, folder, files):
    return [name for name in NAMES if
            (folder/(name+"."+ext(sid))).read_bytes() != files[name].encode()]


def execute(folder, stage):
    sp.run(["gcc", "-O2", DATA/"oracle.c", "bill.o", "credits.o", "-o", "test"],
           cwd=folder, check=True)
    nanos, checksum = sp.check_output(["./test",str(stage)],cwd=folder,text=True).split()
    return int(nanos)/1e6, checksum


def write(folder, sid, files):
    for name, source in files.items():
        (folder/(name+"."+ext(sid))).write_text(source)


def objects(folder):
    return [digest(folder/(n+".o")) for n in NAMES]


def sample(folder, sid, before, after):
    write(folder,sid,before)
    start = perf_counter_ns()
    clean_peak = build(sid,folder,NAMES)
    clean = perf_counter_ns()-start
    execute(folder,3)
    # This two-file external driver compares source bytes against a supplied
    # snapshot. It assumes fixed tools and flags, with no build-system startup.
    start = perf_counter_ns()
    unchanged = changed(sid,folder,before)
    noop = perf_counter_ns()-start
    assert not unchanged
    write(folder,sid,after)
    start = perf_counter_ns()
    keys = changed(sid,folder,before)
    edit_peak = build(sid,folder,keys)
    edit = perf_counter_ns()-start
    assert keys == ["credits"]
    hashes = objects(folder)
    runtime, checksum = execute(folder,4)
    build(sid,folder,NAMES)
    assert hashes == objects(folder)
    return dict(clean_ms=clean/1e6, edited_ms=edit/1e6, unchanged_us=noop/1e3,
                clean_peak_kib=clean_peak, edited_peak_kib=edit_peak,
                batch_ms=runtime, checksum=checksum)


def stats(values):
    mid = median(values)
    return [mid, median(abs(x-mid) for x in values)]


def info(*cmd):
    return sp.check_output(cmd,text=True).strip()


def measure():
    report = dict(affinity=sorted(os.sched_getaffinity(0)), python=platform.python_version(),
                  cpu=next(s for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name")),
                  gcc=info("gcc","-dumpfullversion"), rust=info("rustc","-Vv"),
                  linker=info("ld","--version").splitlines()[0], rounds=[], results={})
    ids = list(range(7,13))
    projects = {}
    for sid in ids:
        scores, _ = assess(sid)
        assert scores == {3:["ok"],4:["ok"]}
        projects[sid] = [files for _, files, _ in drafts(sid)]
        report["results"][sid] = dict(samples=[])
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for i in range(-1,6):
            order = ids[i//2:]+ids[:i//2]
            if i%2:
                order.reverse()
            report["rounds"].append(order)
            for sid in order:
                row = sample(folder,sid,*projects[sid])
                result = report["results"][sid]
                if i < 0:
                    asm = sp.check_output(
                        ["objdump","-d","bill.o","credits.o"],cwd=folder,text=True)
                    result.update(sha256=objects(folder),
                                  object_bytes=[(folder/(n+".o")).stat().st_size for n in NAMES],
                                  disassembly=asm.splitlines())
                else:
                    assert objects(folder) == result["sha256"]
                    result["samples"].append(row)
    checksums = set()
    for result in report["results"].values():
        rows = result["samples"]
        checksums.update(r["checksum"] for r in rows)
        result["median_mad"] = {k:stats([r[k] for r in rows]) for k in rows[0] if k!="checksum"}
    assert len(checksums)==1
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    measure()
