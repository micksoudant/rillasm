"""Count complete messages with fixed source and stdin paths."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys

ROOT=Path(__file__).resolve().parents[2]
src=(ROOT/"examples/abi/library.rill").read_bytes()
old=Path(sys.argv[1]).resolve()
payload={}
for label,base in (("before",old),("candidate",ROOT)):
    payload[label+"_skill"]=(base/"skills/rillasm/SKILL.md").read_bytes()
    payload[label+"_symbols"]=sp.check_output([base/"rill","symbols","-"],input=src)
payload["reference"]=(ROOT/"skills/rillasm/references/signatures.txt").read_bytes()
a,b=[json.loads(payload[k+"_symbols"]) for k in ("before","candidate")]
for name,row in b["symbols"].items():
    if row.pop("order")!=list(row["args"]):
        raise ValueError(name)
if a!=b:
    raise ValueError("unexpected symbol drift")
js="""const {getEncoding}=require('js-tiktoken'), lines=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
const enc=['o200k_base','cl100k_base'].map(k=>[k,getEncoding(k)])
console.log(JSON.stringify(lines.map(s=>Object.fromEntries(enc.map(([k,t])=>[k,t.encode(s).length])))))"""
counts=json.loads(sp.check_output(["node","-e",js],cwd=ROOT,
                 input=json.dumps([s.decode() for s in payload.values()]).encode()))
print(json.dumps({key:dict(sha256=hashlib.sha256(data).hexdigest(),**n)
                  for (key,data),n in zip(payload.items(),counts,strict=True)},indent=2))
