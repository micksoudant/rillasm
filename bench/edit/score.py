"""Check the frozen drafts against byte-count oracles, outside the agent's packet."""
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
root=Path(sys.argv[1]).resolve()
rng=random.Random(719)
cases=[b"",bytes(range(256))*19,b"09/:",b"0"*4095+b"99",b"9"*65539]
cases.extend(rng.randbytes(n) for n in (1,2,63,4095,4096,4097,8201,103019))
rows=[]
for i in range(2 if "--lean" in sys.argv else 4):
    d=root/str(i)
    attempts=[json.loads(line) for line in (d/"attempts.jsonl").read_text().splitlines()]
    assert len(attempts)<=8
    drafts=list(dict.fromkeys([a["source"] for a in attempts]+[(d/"main.rill").read_text()]))
    final=(d/"main.rill").read_text()
    if drafts[-1]!=final:
        drafts.append(final)
    checks=[]
    for src in drafts:
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            (t/"main.rill").write_text(src)
            if (d/"digits.rill").exists(): (t/"digits.rill").write_bytes((d/"digits.rill").read_bytes())
            p=sp.run([sys.executable,"-B",d/"skill/scripts/rill.py","build",t/"main.rill","-o",t/"app"],capture_output=True)
            correct=0
            if p.returncode==0:
                for data in cases:
                    run=sp.run([t/"app"],input=data,capture_output=True,timeout=5)
                    correct+=run.returncode==0 and run.stdout==f"{sum(48<=x<=57 for x in data)}\n".encode()
            checks.append(correct)
    rows.append(dict(packet=i,attempts=attempts,checks=checks,cases=len(cases),final=drafts[-1]))
print(json.dumps(rows,indent=2).replace(str(root),"PACKETS"))
