"""Replay the eight frozen public repair transcripts and verify native behavior."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess as sp
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = "24f30e352ab249df53eeafa299f51aaca4d95492"


def run(*args, cwd, ok=0):
    p = sp.run(args, cwd=cwd, capture_output=True, timeout=30)
    if p.returncode != ok:
        raise RuntimeError((str(args[0]), p.returncode, p.stderr.decode()))
    return p.stdout


def prepare(root):
    archive = run("git","archive",PIN,"rill","compiler","skills/rillasm/SKILL.md",cwd=ROOT)
    (root/"base").mkdir()
    sp.run(["tar","-xf","-","-C",root/"base"],input=archive,check=True)
    (root/"next").mkdir()
    shutil.copy(ROOT/"rill",root/"next")
    shutil.copytree(ROOT/"compiler",root/"next/compiler",ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("cases.json","desk.py"):
        shutil.copy(HERE/name,root)


def replay(root):
    logs = json.loads((HERE/"events.json").read_text())
    assert len(logs) == 8
    for i, events in enumerate(logs, 1):
        for event in events:
            command = shlex.split(event["request"])
            assert command[:3] == ["python3","work/width22/desk.py",str(i)]
            output = run("python3","desk.py",*command[2:],cwd=root)
            assert output.decode() == event["reply"]
        folder = root/"work"/str(i)
        assert events == json.loads((folder/"events.json").read_text())
        assert events[-1]["done"] and events[-1]["reply"] == "ok\n"
        assert sum(e["action"]=="send" for e in events) == 1
        other = root/"work"/("1" if i<=4 else "5")
        assert (folder/"edit.rk").read_bytes() == (other/"edit.rk").read_bytes()


def native(root, case):
    # All four public drafts for each case are byte identical after replay.
    d = root/"work"/str(1+case*4)
    previous = {}
    for variant in ["base","next"]:
        rill = root/variant/"rill"
        for mode, name in [("header","api.h"),("c","unit.c"),("obj","unit.o")]:
            target = ["--target","x86-64"] if mode=="obj" else []
            run(rill,mode,"edit.rk","--against","contract.rk",*target,"-o",name,cwd=d)
            data = (d/name).read_bytes()
            assert previous.setdefault(name,data) == data
        for opt, source in [("-O0","unit.c"),("-O3","unit.c"),("-O3","unit.o")]:
            run("gcc",opt,"-std=c11","-Werror",f"-DCASE={case}","-I.",HERE/"oracle.c",
                source,"-o","check",cwd=d)
            assert run("./check",cwd=d) == b"ok\n"

    # Replace the computation without changing the ABI. Both bad semantics must fail.
    bad = ["moments(sample):u16->u64=sample*sample&65535",
           "pack(src,$bias,!dst):u8:=src>255-bias?223:min(src+bias,223)"][case]
    lines = (d/"edit.rk").read_text().splitlines()
    lines[1-case] = bad
    (d/"mutant.rk").write_text("\n".join(lines)+"\n")
    run(rill,"obj","mutant.rk","--against","contract.rk","-o","mutant.o",cwd=d)
    run("gcc","-O3","-std=c11","-Werror",f"-DCASE={case}","-I.",HERE/"oracle.c",
        "mutant.o","-o","mutant",cwd=d)
    run("./mutant",cwd=d,ok=1)
    return {k:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in previous.items()}


def timed(argv, cwd, status):
    start = time.perf_counter_ns()
    with sp.Popen(argv, cwd=cwd, stdout=sp.DEVNULL, stderr=sp.DEVNULL) as p:
        _, code, usage = os.wait4(p.pid,0)
        p.returncode = os.waitstatus_to_exitcode(code)
        if p.returncode != status:
            raise RuntimeError((argv,p.returncode))
    return [(time.perf_counter_ns()-start)/1e6, usage.ru_maxrss]


def measure(root):
    d = root/"work"/"1"
    bad = json.loads((HERE/"cases.json").read_text())[0]["edit"]
    (d/"wrong.rk").write_text(bad)
    # Padded but valid module to expose the cost of retaining source and scanning lines.
    padding = (" "*127+"\n")*8192
    (d/"padded.rk").write_text(padding+(d/"contract.rk").read_text())
    sample = {}
    for label, args, status in [
        ("fail", ["check","wrong.rk","--against","contract.rk"],1),
        ("sig", ["sig","contract.rk","--only","moments"],0),
        ("pass", ["check","edit.rk","--against","contract.rk"],0),
        ("build", ["obj","edit.rk","--against","contract.rk","-o","measured.o"],0),
        ("large_failure", ["check","wrong.rk","--against","padded.rk"],1),
        ("large_success", ["check","edit.rk","--against","padded.rk"],0),
    ]:
        rows = sample[label] = {"base":[],"next":[]}
        for i in range(11):
            for variant in (["base","next"] if i%2 else ["next","base"]):
                reading = timed([root/variant/"rill",*args],d,status)
                if i:
                    rows[variant].append(reading)
    return sample


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        prepare(root)
        replay(root)
        print(json.dumps(dict(baseline=PIN,python=platform.python_version(),target=platform.machine(),
                              gcc=run("gcc","--version",cwd=root).decode().splitlines()[0],
                              artifacts=[native(root,c) for c in range(2)],
                              ms_and_peak_kib=measure(root)),indent=2))
