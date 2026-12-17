"""Create fresh packages for the interface pilot. Arguments are a scratch root."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys

repo=Path(__file__).resolve().parents[2]
root=Path(sys.argv[1]).resolve()
brief="""Repair the caller in main.rill so the program prints one decimal line containing
the total number of bytes between ASCII '0' and '9' inclusive in raw stdin.
Reuse the provided tally function unchanged. Preserve streaming and the 4096-byte
chunk size. Only edit main.rill. Work from this directory and the included skill.
Run compiler commands only through ./rill, at most eight times, including checks.
Use the packaged test command if available, otherwise verify 3 for 'A1b22'.
Return the result and any limitation. No external resources.
"""
helper="""def tally(data:buf,low:u8,high:u8)->u64:
    n=0
    for v in data:
        if v>=low and v<=high: n+=1
    return n
"""
caller="""def main():
    low=48
    high=57
    n=0
    for b in chunks(4096): n+=tally(low,high,b)
    print(n)
    return 0
"""
wrapper='''#!/usr/bin/env python3
from pathlib import Path
import json,subprocess as sp,sys,time
before=Path("main.rill").read_text()
start=time.monotonic_ns()
p=sp.run([sys.executable,"-B","skill/scripts/rill.py",*sys.argv[1:]],capture_output=True)
ms=(time.monotonic_ns()-start)/1e6
with Path("attempts.jsonl").open("a") as f:
    print(json.dumps(dict(source=before,args=sys.argv[1:],ms=ms,rc=p.returncode,
        out=p.stdout.decode(),err=p.stderr.decode())),file=f)
sys.stdout.buffer.write(p.stdout)
sys.stderr.buffer.write(p.stderr)
sys.exit(p.returncode)
'''
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

lean = "--lean" in sys.argv
for i in range(2 if lean else 4):
    d=root/str(i)
    d.mkdir(parents=True)
    old=not lean and i in (1,2)
    rev="c52d113" if old else "aca06e3"
    tar=sp.check_output(["git","archive",rev+":skills/rillasm"],cwd=repo)
    (d/"skill").mkdir()
    sp.run(["tar","-xf","-","-C",d/"skill"],input=tar,check=True)
    if lean:
        (d/"skill/SKILL.md").write_bytes(Path(__file__).with_name("lean.md").read_bytes())
    if not old:
        (d/"digits.rill").write_text("@export\n"+helper)
        (d/"rill.json").write_text(json.dumps(dict(version=1,entry="main.rill",tests=[
            dict(stdin="A1b22",stdout="3\n"),dict(stdin="",stdout="0\n")])))
    (d/"main.rill").write_text((helper+"\n" if old else "from digits import tally\n\n")+caller)
    (d/"rill").write_text(wrapper)
    (d/"rill").chmod(0o755)
    (d/"brief.txt").write_text(brief)
    print(json.dumps({str(p.relative_to(d)):digest(p) for p in sorted(d.rglob("*")) if p.is_file()}))
