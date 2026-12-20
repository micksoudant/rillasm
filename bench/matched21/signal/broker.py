"""One-file trial. Preserve immutable submission text before invoking a compiler."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

root = Path(os.environ["SIGNAL"])
data = Path(os.environ["FROZEN"])
sid, action = sys.argv[1:]
assert sid in ("1","2","3","4","5","6")
guide = ("original","short","rust")[(int(sid)-1)%3]
rust = guide=="rust"
path = root/(sid+".json")
log = json.loads(path.read_text()) if path.exists() else []
event = dict(request=sid+" "+action, begin=time.time())

def answer():
    if log and (log[-1]["reply"].endswith("DONE\n") or event["begin"]-log[0]["begin"]>300):
        return "DONE"
    if action=="task" and not log:
        return ("Rust 2021" if rust else "RillASM 2.0.0 kernels (.rk)")+"\n"+(data/"holdout").read_text().rstrip()
    if action=="guide" and not any(e["request"].endswith(" guide") for e in log):
        return (data/guide).read_text().rstrip()
    if action!="send":
        return "Invalid request"
    source = sys.stdin.read()
    event["request"]+=" <<'END'\n"+source+"END"
    event["source"]=source
    event["reply"]="Interrupted\n"
    path.write_text(json.dumps(log+[event],indent=2)+"\n")
    with tempfile.TemporaryDirectory() as d:
        name = "signal.rs" if rust else "signal.rk"
        Path(d,name).write_text(source)
        cmd = (["rustc","--edition=2021","-O","-C","panic=abort","-C","target-cpu=x86-64","--crate-type=lib","--emit=obj"]
               if rust else [os.environ["RILL"],"obj","--target","x86-64"])
        try:
            p = sp.run(cmd+[name,"-o","signal.o"],cwd=d,capture_output=True,text=True,timeout=10)
            error = p.stderr+p.stdout if p.returncode else ""
        except sp.TimeoutExpired:
            error = "Compiler timeout"
    if not error:
        return "Compiled\nDONE"
    return error+("\nDONE" if any("source" in e for e in log) else "\nRetry")

event["reply"]=answer()+"\n"
event["end"]=time.time()
path.write_text(json.dumps(log+[event],indent=2)+"\n")
print(event["reply"],end="")
