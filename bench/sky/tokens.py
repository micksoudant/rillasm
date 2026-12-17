"""Count complete sources and compare assembly of equivalent spellings."""
import json
import re
import subprocess as sp
from run import stages, repo, sha
import sys
sys.path.insert(0,str(repo))
from agent.dense import parse, pack, unpack, compact
from build import assemble

programs=stages()
programs["decimal"]=re.sub(r"0x[0-9a-f]+",lambda m:str(int(m[0],16)),programs["old"])
variants={}
report={}
for key,src in programs.items():
    v=variants[key]=dict(authored=src,compact=compact(src,parse(src)))
    forms=list(v.values())
    for mode in ("ascii","han"):
        v[mode]=pack(src,mode,True)
        forms.append(unpack(v[mode],mode))
    report[key]=dict(sha256=sha(src.encode()),assembly={})
    for target in ("x86-64","portable"):
        digests={sha(assemble(parse(p),"auto",target,4)[0].encode()) for p in forms}
        if len(digests)!=1:
            raise ValueError((key,target,"spelling drift"))
        report[key]["assembly"][target]=digests.pop()
if report["old"]["assembly"]!=report["decimal"]["assembly"]:
    raise ValueError("integer spelling changed the lowering")
js="""
const input=JSON.parse(require('fs').readFileSync(0,'utf8')),out={};
for(const name of ['o200k_base','cl100k_base']){
    const t=require('js-tiktoken').getEncoding(name);
    for(const [k,v] of Object.entries(input)){
        if(!out[k])out[k]={};
        out[k][name]=Object.fromEntries(Object.entries(v).map(([m,s])=>[m,t.encode(s).length]));
    }
}
console.log(JSON.stringify(out))
"""
counts=json.loads(sp.check_output(["node","-e",js],input=json.dumps(variants),text=True))
for k in report: report[k]["tokens"]=counts[k]
print(json.dumps(report,indent=2))
