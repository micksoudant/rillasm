"""Reproduce the spelling comparison and verify actual emitted assembly for each target."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
import tempfile

here=Path(__file__).resolve().parent
repo=here.parents[1]
sys.path.insert(0,str(repo))
from agent.dense import parse,unpack
from agent.implicit import expand
import build
data=json.loads((here/"inputs.json").read_text())

def digest(code):
    return hashlib.sha256(code.encode()).hexdigest()

def words(sets):
    js="""const tok=require("js-tiktoken"),s=JSON.parse(require("fs").readFileSync(0));
    const r={};for(const k of ["o200k_base","cl100k_base"]){
    let t=tok.getEncoding(k);r[k]=Object.fromEntries(Object.entries(s).map(([name,arr])=>[name,arr.map(src=>t.encode(src).length)]));}
    console.log(JSON.stringify(r))"""
    return json.loads(sp.check_output(["node","-e",js],input=json.dumps(sets).encode()))

def main():
    report={"forms":["loop","kernel","dense","positional","declared"],"tokens":words({k:[s+"\n" for s in row] for k,row in data.items()}),
            "assembly":{},"executed":{}}
    forms=["\n".join(items)+"\n" for items in zip(*data.values())]
    inputs=[forms[0],forms[1],unpack(forms[2]),expand(forms[3]),expand(forms[4],declared=True)]
    funcs=[parse(s) for s in inputs]
    report["whole_file"]=words({"six":forms})
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for tag,target,backend in [("baseline","x86-64","gcc"),("portable","portable","gcc"),
                                   ("arm","aarch64","gcc"),("gcc","avx2","gcc"),("direct","avx2","direct")]:
            cc=build.compiler(target)
            runs=build.runner(target)
            asm=[build.assemble(f,backend if i else "gcc",target,4)[0] for i,f in enumerate(funcs)]
            if len(set(asm[1:]))!=1: raise ValueError(f"{tag} assembly changed")
            if len({build.header(f) for f in funcs[1:]})!=1: raise ValueError("header mismatch")
            report["assembly"][tag]=dict(loop=digest(asm[0]),kernel=digest(asm[1]))
            for i in (0,1):
                (d/"api.h").write_text(build.header(funcs[i]))
                (d/"probe.s").write_text(asm[i])
                sp.run([cc,"-O2",*(["-static"] if runs else []),"-I",d,here/"check.c",d/"probe.s","-o",d/"test"],check=True)
                result=sp.check_output([*runs,d/"test"],text=True).strip()
                report["executed"][tag+("-loop" if not i else "-kernel")]=result
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
