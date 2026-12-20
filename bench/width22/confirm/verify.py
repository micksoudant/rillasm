"""Replay the follow-up, check native behavior and time only signature extraction."""
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shlex
import sys
import tempfile
from time import perf_counter_ns

from setup import stage
from replay import run

HERE = Path(__file__).resolve().parent


def replay(root):
    logs = json.loads((HERE/"events.json").read_text())
    assert len(logs) == 4
    first = root/"work/1"
    for i, events in enumerate(logs, 1):
        for event in events:
            command = shlex.split(event["request"])
            assert command[:3] == ["python3","work/confirm/desk.py",str(i)]
            output = run("python3","desk.py",*command[2:],cwd=root)
            assert output.decode() == event["reply"]
        folder = root/"work"/str(i)
        assert events == json.loads((folder/"events.json").read_text())
        assert events[-1]["done"] and events[-1]["reply"] == "ok\n"
        drafts = list(folder.glob("draft*.rk"))
        assert len(drafts) == 1
        assert drafts[0].read_bytes() == (folder/"edit.rk").read_bytes() == (first/"edit.rk").read_bytes()
    return first


def native(root, d):
    outputs = {}
    for variant in ["base","next"]:
        rill = root/variant/"rill"
        for mode, name in [("header","api.h"),("c","unit.c"),("obj","unit.o")]:
            target = ["--target","x86-64"] if mode=="obj" else []
            run(rill,mode,"edit.rk","--against","contract.rk",*target,"-o",name,cwd=d)
            data = (d/name).read_bytes()
            assert outputs.setdefault(name,data) == data
        for opt, source in [("-O0","unit.c"),("-O3","unit.c"),("-O3","unit.o")]:
            run("gcc",opt,"-std=c11","-Werror","-I.",HERE/"oracle.c",source,"-o","check",cwd=d)
            run("./check",cwd=d)
    bad = (d/"edit.rk").read_text().replace("qty*rate","qty*rate&255")
    (d/"bad.rk").write_text(bad)
    run(rill,"obj","bad.rk","--against","contract.rk","-o","bad.o",cwd=d)
    run("gcc","-O3","-I.",HERE/"oracle.c","bad.o","-o","bad",cwd=d)
    run("./bad",cwd=d,ok=1)
    return {k:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in outputs.items()}


def isolate(root, d):
    # Both implementations use the same validated, already parsed input.
    sys.path.insert(0,str(root/"base/compiler"))
    from core import parse
    source = (d/"contract.rk").read_bytes().decode()
    funcs = parse(source)
    implementations = {}
    for name in ("base","next"):
        spec = spec_from_file_location(name,root/name/"compiler/edits.py")
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        implementations[name] = module.signatures
    samples = {"base":[],"next":[]}
    for i in range(21):
        for name in (["base","next"] if i%2 else ["next","base"]):
            start = perf_counter_ns()
            header = implementations[name](source,funcs,"subtotal")
            elapsed = perf_counter_ns()-start
            assert header == "subtotal(qty,$rate):u8->u32=\n"
            if i:
                samples[name].append(elapsed/1e6)
    return samples


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        stage(root)
        folder = replay(root)
        print(json.dumps(dict(artifacts=native(root,folder),sig_ms=isolate(root,folder)),indent=2))
