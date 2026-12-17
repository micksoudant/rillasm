"""Measure four stages and compare generated code of each verified spelling."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from run import prepare, repo
from portfolio import sha
sys.path.insert(0,str(repo))
from agent.dense import parse, pack, unpack, compact
from build import assemble

with tempfile.TemporaryDirectory() as tmp:
    paths = prepare(Path(tmp))
    sources = {k:p.read_text() for k,p in paths.items()}
    for key in ("old","endian"):
        s = sources[key]
        sources["peek_"+key] = s[s.index("def peek"):s.index("def amplitude")]
    variants = {}
    results = {}
    for key,s in sources.items():
        v = variants[key] = dict(authored=s, compact=compact(s,parse(s)))
        programs = list(v.values())
        for mode in ("ascii","han"):
            v[mode] = pack(s,mode,True)
            programs.append(unpack(v[mode],mode))
        results[key] = dict(sha256=sha(s.encode()), assembly={})
        for target in ("x86-64","aarch64"):
            hashes = {sha(assemble(parse(p),"auto",target,4)[0].encode()) for p in programs}
            if len(hashes)!=1:
                raise ValueError((key,target,hashes))
            results[key]["assembly"][target] = hashes.pop()
    if results["peek_old"]["assembly"]!=results["peek_endian"]["assembly"]:
        raise ValueError("isolated peek assembly differs")
    js = """
const data=JSON.parse(require('fs').readFileSync(0,'utf8')),out={};
for(const name of ['o200k_base','cl100k_base']){
    const t=require('js-tiktoken').getEncoding(name);
    for(const [k,v] of Object.entries(data)){
        if(!out[k])out[k]={};
        out[k][name]=Object.fromEntries(Object.entries(v).map(([m,s])=>[m,t.encode(s).length]));
    }
}
console.log(JSON.stringify(out))
"""
    counts=json.loads(sp.check_output(["node","-e",js],input=json.dumps(variants),text=True))
    for k in results:
        results[k]["tokens"]=counts[k]
    print(json.dumps(results,indent=2))
