"""Profile a new native author answer, in separate copies without and with rill prepare."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import time

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve().parent
src=json.loads((here/"trials.json").read_text())["samples"]["denergy1"][0]["source"]


def measure(*cmd,data=None):
    start=time.perf_counter_ns()
    run=sp.run(cmd,input=data,cwd=p,capture_output=True,check=True)
    return (time.perf_counter_ns()-start)/1e6,run.stdout


with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name in ("bare","prepared"):
        shutil.copytree(root/"compiler",p/name/"compiler",ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(root/"rill",p/name/"rill")
    print("prepare",round(measure("./prepared/rill","prepare")[0],4))
    sys.path.insert(0,str(p/"bare"/"compiler"))
    import app,app_cli
    for workload,source in (("unit",src),("many","\n".join(src.replace("energy",f"e{i}").replace(
            "jumps",f"j{i}") for i in range(80)))):
        (p/"answer.ra").write_text(source)
        code=app.translate([("answer.ra",source)],[]).encode()
        check=app_cli.command("x86-64","check",{})+["-flto","-fno-fat-lto-objects","-S","-o","/dev/null"]
        build=app_cli.command("x86-64","obj",{})+["-c","-o","reference.o"]
        measure(*build,data=code)
        ref=(p/"reference.o").read_bytes()
        for trial in range(8):
            start=time.perf_counter_ns()
            translated=app.translate([("answer.ra",source)],[]).encode()
            print(workload,trial,"translate",round((time.perf_counter_ns()-start)/1e6,4))
            assert translated==code
            for name in (("bare","prepared") if trial%2==0 else ("prepared","bare")):
                tool="./"+name+"/rill"
                for key,args in (("version",["--version"]),("check",["app","answer.ra"]),
                                 ("obj",["app","answer.ra","--emit","obj","-o","answer.o"])):
                    if workload=="many" and key in ("obj","version"):
                        continue
                    elapsed,out=measure(tool,*args)
                    if key=="obj":
                        assert (p/"answer.o").read_bytes()==ref
                    print(workload,trial,name+"-"+key,round(elapsed,4))
            print(workload,trial,"gcc-check",round(measure(*check,data=code)[0],4))
            if workload=="unit":
                print(workload,trial,"gcc-obj",round(measure(*build,data=code)[0],4))
                elapsed,out=measure("./prepared/rill","batch",data=b'["app","answer.ra"]\n'*8)
                assert len(out.splitlines())==8 and all(json.loads(x)["ok"] for x in out.splitlines())
                print(workload,trial,"batch-check",round(elapsed/8,4))
