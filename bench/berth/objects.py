"""Fresh compilation and checked replay, excluding host compile and execution from build time."""
from pathlib import Path
import json
import platform
import tempfile
import subprocess as sp
from time import perf_counter_ns
from statistics import median

ROOT=Path(__file__).resolve().parents[2]
GAME=ROOT/"demos/berth"
REV="863b330d346f355ec26bf73790126e4b23b0fdcc"


def run(d):
    def tool(*args):
        return sp.check_output(args,cwd=d)
    archive=sp.check_output(["git","archive",REV,"rill","compiler"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    (d/"tides.rk").write_bytes((GAME/"tides.rk").read_bytes())
    (d/"new").symlink_to(ROOT/"rill")
    tool("./new","header","tides.rk","-o","tides.h")
    commands={
        "old":[["./rill","asm","tides.rk","--target","avx2","-o","lib.s"],["as","--64","lib.s","-o","old.o"]],
        "native":[["./new","obj","tides.rk","--target","avx2","-o","native.o"]],
        "wasm":[["./new","wasm","tides.rk","-o","game.wasm"]]}
    report=dict(control=REV,python=platform.python_version(),clang=tool("clang","--version").decode().splitlines()[0],
                commands=commands,ms={},bytes={})
    samples={name:[] for name in commands}
    expected=json.loads((GAME/"trace.json").read_text())
    for i in range(13):
        for j in range(3):
            name=list(commands)[(i+j)%3]
            start=perf_counter_ns()
            for cmd in commands[name]:
                tool(*cmd)
            elapsed=(perf_counter_ns()-start)/1e6
            output=d/commands[name][-1][-1]
            if i:
                samples[name].append(elapsed)
            if name=="wasm":
                tool("node",GAME/"verify.js",output)
            else:
                tool("gcc","-O2","-I.","-DTRACE",GAME/"voyage.c",GAME/"replay.c",output,"-o","replay")
                assert list(map(json.loads,tool("./replay").splitlines()))==expected
                (d/"replay").unlink()
            report["bytes"][name]=output.stat().st_size
            output.unlink()
            if name=="old":
                (d/"lib.s").unlink()
    for name,xs in samples.items():
        m=median(xs)
        report["ms"][name]=dict(median=m,mad=median(abs(x-m) for x in xs),samples=xs)
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
