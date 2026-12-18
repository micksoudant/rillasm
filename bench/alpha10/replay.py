"""Recheck drafts with their assigned compiler and compare generated programs."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
import tempfile
from verify import check

here=Path(__file__).resolve().parent
old=Path(sys.argv[1]).resolve()
new=here.parents[1]/"rill"
trials=json.loads((here/"trials.json").read_text())
assert trials["guides"]["c"]==(here.parents[1]/"skills/rillasm/STREAM.md").read_text()
assert trials["guides"]["a"]==trials["guides"]["b"]
direct={}
with tempfile.TemporaryDirectory() as d:
    for name,drafts in trials["samples"].items():
        task=name[1:-1]
        compiler=old if name[0]=="a" else new
        for draft in drafts:
            status=check(compiler,task,draft["source"])
            if status+"\n"!=draft["reply"]:
                raise SystemExit(f"{name} reply changed: {status}")
        if status!="PASS":
            raise SystemExit(name+" unresolved")
        source=drafts[-1]["source"]
        sp.run([new,"build","-","-o","run"],input=source,text=True,cwd=d,check=True)
        executable=(Path(d)/"run").read_bytes()
        if task in ("levels","mid"):
            sp.run([new,"asm","-","--backend","direct","-o","test.s"],input=source,
                   text=True,cwd=d,check=True)
            assert "psadbw" in (Path(d)/"test.s").read_text()
            assert direct.setdefault(task,executable)==executable
        print(name,len(drafts),len(executable),hashlib.sha256(executable).hexdigest()[:16])
