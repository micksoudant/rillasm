"""Reproduce the second packet using the current compiler for both arms."""
import json
from pathlib import Path
import subprocess as sp
import tempfile

HERE=Path(__file__).resolve().parent
RILL=HERE.parents[2]/"rill"
CALLER="""
#include "api.h"
#include <assert.h>
int main(void){
    uint32_t a[]={1,3,UINT32_MAX,22}, b[]={3,4,0,9}, z=0;
    uint16_t data[]={0,65535,34,11}, result[4];
    for(unsigned n=0;n<=4;n++){
        if(n) z+=a[n-1]^b[n-1];
        assert(rill_dist(b,a,n)==z);
        rill_lower(data,34,result,n);
        for(unsigned j=0;j<n;j++) assert(result[j]==(uint16_t)(data[j]-34));
    }
}
"""


def grade(src,d):
    lines=src.splitlines()
    if len(lines)!=4:
        return [False]*4
    ok=[]
    for i,table in enumerate([bytes(x-x%8 for x in range(256)),
                              bytes(x-48 if 48<=x<=57 else 255 for x in range(256))]):
        (d/"t.rk").write_text(lines[i])
        p=sp.run([RILL,"run","t.rk"],cwd=d,input=bytes(range(256))*257,capture_output=True,timeout=10)
        ok.append(p.returncode==0 and p.stdout==table*257)
    (d/"lib.rk").write_text("\n".join(lines[2:]))
    (d/"ref.rk").write_text("dist ba=b\nlower(data,$amount,!result):u16:=amount")
    sp.run([RILL,"header","lib.rk","--against","ref.rk","-o","api.h"],cwd=d,check=True)
    sp.run([RILL,"asm","lib.rk","-o","lib.s"],cwd=d,check=True)
    (d/"caller.c").write_text(CALLER)
    sp.run(["gcc","caller.c","lib.s","-o","caller"],cwd=d,check=True)
    sp.run([d/"caller"],cwd=d,check=True,timeout=10)
    return ok+[True,True]


def run(d):
    drafts=json.loads((HERE/"answers.json").read_text())
    rows,parts={},[]
    for i in range(1,9):
        slot=f"{i:02}"
        src=drafts[slot]
        revised=i in (1,4,5,8)
        skill=(HERE/("skill.md" if revised else "../before.md")).read_text()
        parts.append([skill,skill+(HERE/"task.txt").read_text(),src])
        rows[slot]=dict(model="sol" if i in (2,4,5,7) else "astra",revised=revised,ok=grade(src,d))
    js="""const tok=require('js-tiktoken'),x=JSON.parse(require('fs').readFileSync(0,'utf8')),a={}
    for(const n of ['o200k_base','cl100k_base']){
    const t=tok.getEncoding(n);a[n]=x.map(parts=>parts.map(p=>t.encode(p).length))}
    console.log(JSON.stringify(a))"""
    costs=json.loads(sp.check_output(["node","-e",js],input=json.dumps(parts).encode()))
    for enc,ns in costs.items():
        for item,(guide,prompt,src) in zip(rows.values(),ns):
            item[enc]=dict(skill=guide,prompt=prompt,source=src,visible=prompt+src)
    return rows


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp).resolve()),indent=2))
