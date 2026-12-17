"""Regrade frozen trusted drafts. Use the original commit for the pilot and HEAD for replay."""
import json
from pathlib import Path
import subprocess as sp
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE="a0cc8f6b201e63157d56f5b9a2c3ac3601490b81"
PROMPT="Read only work/speed/{}/card. Follow it. Its ./put is authorized for this local test. No other access or delegation."
CALLER = """
#include "api.h"
#include <assert.h>
int main(void) {
    uint32_t x[]={0,7,9,999999}, y[]={1,7,0,17}, z=0;
    uint16_t a[]={1,4096,65535,0},b[4];
    for(unsigned n=0;n<=4;n++) {
        if(n) { uint32_t d=y[n-1]-x[n-1]; z+=d*d; }
        assert(rill_diff(y,x,n)==z);
        rill_add(41,a,b,n);
        for(unsigned j=0;j<n;j++) assert(b[j]==(uint16_t)(41+a[j]));
    }
}
"""


def grade(rill,src,d):
    lines=src.splitlines()
    if len(lines)!=4:
        raise ValueError("unexpected submission size")
    results=[]
    for i,table in enumerate([bytes(min(210,max(20,x)) for x in range(256)),
                              bytes((x>>4)|(x<<4&255) for x in range(256))]):
        (d/"t.rk").write_text(lines[i])
        p=sp.run([rill,"build","t.rk","-o","prog","--json"],cwd=d,capture_output=True)
        if p.returncode:
            results.append(json.loads(p.stderr)["error"]["code"])
            continue
        data=bytes(range(256))*257
        out=sp.check_output([d/"prog"],input=data,cwd=d,timeout=10)
        results.append("pass" if out==table*257 else "wrong")
    (d/"lib.rk").write_text("\n".join(lines[2:]))
    (d/"ref.rk").write_text("diff yx=y\nadd($bias,values,!dest):u16:=bias")
    sp.run([rill,"header","lib.rk","--against","ref.rk","-o","api.h"],cwd=d,check=True)
    sp.run([rill,"asm","lib.rk","-o","lib.s"],cwd=d,check=True)
    (d/"caller.c").write_text(CALLER)
    sp.run(["gcc","caller.c","lib.s","-o","caller"],cwd=d,check=True)
    sp.run([d/"caller"],cwd=d,check=True,timeout=10)
    return results+["pass","pass"]


def run(d):
    (d/"base").mkdir()
    archive=sp.check_output(["git","archive",BASE,"rill","compiler"],cwd=ROOT)
    sp.run(["tar","-xf","-","-C",d/"base"],input=archive,check=True)
    items,parts={},[]
    for i in range(1,9):
        slot=f"{i:02}"
        guide="before" if i in (1,4,5,8) else "after"
        model="sol" if i in (1,3,6,8) else "astra"
        src=(HERE/"drafts"/(slot+".txt")).read_text()
        rill=d/"base/rill" if guide=="before" else ROOT/"rill"
        outcome=grade(rill,src,d)
        items[slot]=dict(model=model,guide=guide,results=outcome)
        parts.append([PROMPT.format(slot),"cat card",(HERE/(guide+".md")).read_text(),
                      (HERE/"task.txt").read_text(),"./put",src,"received\n","done"])
    js="""const tok=require('js-tiktoken'),x=JSON.parse(require('fs').readFileSync(0,'utf8')),a={}
    for(const n of ['o200k_base','cl100k_base']){
    const t=tok.getEncoding(n);a[n]=x.map(parts=>parts.map(p=>t.encode(p).length))}
    console.log(JSON.stringify(a))"""
    costs=json.loads(sp.check_output(["node","-e",js],input=json.dumps(parts).encode()))
    for enc,rows in costs.items():
        for item,ns in zip(items.values(),rows):
            item[enc]=dict(skill=ns[2],source=ns[5],visible=sum(ns))
    return items


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
