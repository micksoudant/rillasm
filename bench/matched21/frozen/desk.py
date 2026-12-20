"""Public study broker. Single trusted author per session. No hidden test feedback."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import time

root = Path(os.environ["STUDY"])
data = root / "frozen"
sid, action, *args = sys.argv[1:]
number = int(sid)
assert 1 <= number <= 12
guide = ["original","short","rust"][(number-1)%3]
ext = "rs" if guide=="rust" else "rk"
language = "Rust 2021" if ext=="rs" else "RillASM 2.0.0 kernels (.rk)"
folder = root / sid
folder.mkdir(exist_ok=True)
log = folder/"log.json"
events = json.loads(log.read_text()) if log.exists() else []
start = 1 if number <= 6 else 3
stage = events[-1]["next"] if events else start
files = {"credits": (data/("start."+ext)).read_text()} if start==1 else json.loads((folder/"inherit.json").read_text())
for event in events:
    if event.get("built"):
        files = event["files"]
tasks = json.loads((data/"tasks.json").read_text())
now = time.time()
entry = dict(stage=stage, next=stage, begin=now, request=" ".join(sys.argv[1:]))
def compile_files():
    with tempfile.TemporaryDirectory() as d:
        for name,source in files.items():
            src = name+"."+ext
            Path(d,src).write_text(source)
            cmd = ([os.environ["RILL"],"obj",src,"--target","x86-64"] if ext=="rk" else
                   ["rustc","--edition=2021","-O","-C","panic=abort","-C","target-cpu=x86-64","--crate-type=lib","--emit=obj",src])
            p = sp.run(cmd+["-o",name+".o"],cwd=d,capture_output=True,text=True,timeout=10)
            if p.returncode:
                return p.stderr+p.stdout
    return ""
def reply():
    if stage>start+1:
        return "DONE"
    if action=="task":
        return language+"\n"+tasks[stage-1]
    if action=="get":
        if sum(e["stage"]==stage and "get" in e for e in events)>=2:
            return "Retrieval limit"
        entry["get"]=args
        return "\n".join(key+"\n"+((data/guide).read_text() if key=="guide" else files.get(key,"absent")) for key in args)
    if action!="send":
        return "Unknown request"
    raw = sys.stdin.read()
    entry["request"]+=" <<'END'\n"+raw+"END"
    pieces = re.split(r"^@(bill|credits)[ \t]*\n",raw,flags=re.M)
    files.update(zip(pieces[1::2],pieces[2::2]))
    entry["files"]=files
    entry.update(built=False, reply="Interrupted\n", end=time.time())
    log.write_text(json.dumps(events+[entry],indent=2)+"\n")
    try:
        err = "Expected complete file(s)" if len(pieces)<3 or pieces[0].strip() or "bill" not in files else compile_files()
    except sp.TimeoutExpired:
        err = "Compiler timeout"
    entry["built"]=not err
    if err and not any(e["stage"]==stage and "built" in e for e in events):
        return err+"\nRetry"
    entry["next"]=stage+1
    return (err or "Compiled")+"\n"+(tasks[stage] if stage==start else "DONE")

entry["reply"]=reply()+"\n"
entry["end"]=time.time()
log.write_text(json.dumps(events+[entry],indent=2)+"\n")
print(entry["reply"],end="")
