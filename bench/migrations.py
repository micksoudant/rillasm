"""Measure the 0.3 project examples against their frozen single-file controls."""
import json
import random
import subprocess as sp
import tempfile
from pathlib import Path
from portfolio import ROOT, run_case, setup, sha, text_bytes

COUNTER="""#include <stdio.h>
#include <stdlib.h>
static size_t calls;
void *__real_calloc(size_t,size_t);
void *__real_malloc(size_t);
void *__real_realloc(void*,size_t);
void *__wrap_calloc(size_t n,size_t s){calls++;return __real_calloc(n,s);}
void *__wrap_malloc(size_t n){calls++;return __real_malloc(n);}
void *__wrap_realloc(void *p,size_t n){calls++;return __real_realloc(p,n);}
__attribute__((destructor)) static void report(void){fprintf(stderr,"%zu",calls);}
"""
def weather():
    # Vary signs, sizes and keys across repeated blocks.
    rows=[f"Station{i%4096};{'-' if i%3 else ''}{(37*i)%1000//10}.{i%10}\n" for i in range(10000)]
    return "".join(rows).encode()

def fixtures():
    rng=random.Random(301)
    yield "life",b"P4\n4096 4096\n"+rng.randbytes(4096*512),None
    yield "transpose",b"P6\n2048 2048\n255\n"+rng.randbytes(2048*2048*3),None
    block=weather()
    yield "weather",block*100,block

def main():
    report=setup()
    report.update(target="x86-64",source={},allocations={},
                  allocation_method="Separate link wrapping program malloc, calloc, realloc calls. Excludes libc internals. Weather at 10k and 1M rows.")
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/"count.c").write_text(COUNTER)
        for tag,data,small in fixtures():
            commands={}
            report["linked_text"][tag]={}
            report["allocations"][tag]={}
            for label,folder in [("control","apps"),("project","examples/projects")]:
                src=ROOT/f"{folder}/{tag}.rill"
                files=json.loads(sp.check_output([ROOT/"rill","check",src,"--json"]))["files"]
                for f in map(Path,files):
                    report["source"][str(f.relative_to(ROOT))]={"sha256":sha(f.read_bytes())}
                asm=d/"a.s"
                exe=d/label
                sp.run([ROOT/"rill","asm",src,"-o",asm],check=True)
                args=["gcc",asm,"-Wl,--gc-sections","-o"]
                sp.run([*args,exe],check=True)
                report["linked_text"][tag][label]=text_bytes(exe)
                commands[label]=[exe]
                sp.run([*args,d/"count",d/"count.c","-Wl,--wrap=calloc,--wrap=malloc,--wrap=realloc"],check=True)
                counts=[]
                for sample in ([small,data] if small else [data]):
                    (d/"input").write_bytes(sample)
                    with (d/"input").open("rb") as inp:
                        p=sp.run([d/"count"],stdin=inp,stdout=sp.DEVNULL,stderr=sp.PIPE,check=True)
                        counts.append(int(p.stderr))
                report["allocations"][tag][label]=counts
            report["results"].append(run_case(d,tag,data,commands,11))
    js="""const fs=require('fs'),t=require('js-tiktoken'),files=process.argv.slice(1);
    const res={};for(const k of ['o200k_base','cl100k_base']){
    const e=t.getEncoding(k);res[k]=Object.fromEntries(files.map(f=>[f,e.encode(fs.readFileSync(f,'utf8')).length]));}
    console.log(JSON.stringify(res))"""
    report["source_tokens"]=json.loads(sp.check_output(["node","-e",js,*report["source"]],cwd=ROOT))
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
