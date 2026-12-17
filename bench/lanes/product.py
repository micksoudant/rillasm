"""Measure equal-work 64-bit high product, including function call overhead."""
import ctypes as C
import json
import os
from pathlib import Path
import random
import shutil
import statistics
import subprocess as sp
import tempfile

here=Path(__file__).resolve().parent
rill=here.parents[1]/"rill"
cpu=min(os.sched_getaffinity(0))
os.sched_setaffinity(0,{cpu})

def out(*cmd):
    return sp.check_output(cmd,text=True)

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for name in ("split","high"):
        asm=out(rill,"asm",here/(name+".rill"))
        if name=="split": asm=asm.replace("rill_x","split_x")
        (d/(name+".s")).write_text(asm)
    arm=out(rill,"asm",here/"high.rill","--target","aarch64")
    if "umulh" not in arm: raise ValueError("unexpected ARM code")
    out("rustc","-O","--crate-type=lib","--emit=obj",here/"high.rs","-o",d/"rust.o")
    objs=[d/"rust.o",d/"split.s",d/"high.s"]
    out("gcc","-O3","-shared",*objs,"-o",d/"test.so")
    out("gcc","-O3",here/"high.c",*objs,"-o",d/"time")
    lib=C.CDLL(str(d/"test.so"))
    rng=random.Random(317)
    pool=[0,1,2,2**32-1,2**32,2**32+1,2**63-1,2**63,2**63+1,2**64-2,2**64-1]
    pairs=[(x,y) for x in pool for y in pool]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(100000)]
    # Also execute the cross-compiled function using the same unsigned integer pairs.
    (d/"arm.c").write_text("""#include <stdint.h>
#include <stdio.h>
extern uint64_t rill_x(uint64_t,uint64_t);
int main(void) {
    uint64_t in[2];
    while (fread(in,sizeof(in),1,stdin)==1) {
        uint64_t high=rill_x(in[0],in[1]);
        if (fwrite(&high,8,1,stdout)!=1) return 1;
    }
    return ferror(stdin)!=0;
}
""")
    (d/"arm.s").write_text(arm)
    out("aarch64-linux-gnu-gcc","-static",d/"arm.c",d/"arm.s","-o",d/"arm")
    runner=shutil.which("qemu-aarch64-static") or "qemu-aarch64"
    output=sp.check_output([runner,d/"arm"],input=b"".join(x.to_bytes(8,"little")+y.to_bytes(8,"little") for x,y in pairs))
    if output!=b"".join((x*y>>64).to_bytes(8,"little") for x,y in pairs): raise ValueError("arm mismatch")
    instructions={}
    for sym in ["split_x","rill_x","x"]:
        fn=getattr(lib,sym)
        fn.argtypes=[C.c_uint64,C.c_uint64]
        fn.restype=C.c_uint64
        if not all(fn(a,b)==a*b>>64 for a,b in pairs): raise ValueError(sym)
        dump=out("objdump","-M","intel","-d","--disassemble="+sym,d/"test.so")
        instructions[sym]=[line.split("\t")[-1] for line in dump.splitlines() if line.count("\t")==2]
    samples=list(zip(*(map(float,row.split()) for row in out(d/"time").splitlines())))
    time={key:dict(median=statistics.median(v),samples=v) for key,v in zip(instructions,samples)}
    files=["split.rill","high.rill","high.rs"]
    js="""const tok=require("js-tiktoken"),fs=require("fs"),r={};for(const k of ["o200k_base","cl100k_base"]){
    const t=tok.getEncoding(k);r[k]=Object.fromEntries(process.argv.slice(1).map(f=>[f,t.encode(fs.readFileSync(f,"utf8")).length]));}
    console.log(JSON.stringify(r))"""
    tokens=json.loads(sp.check_output(["node","-e",js,*files],cwd=here))
    print(json.dumps(dict(gcc=out("gcc","-dumpfullversion").strip(),rust=out("rustc","-V").strip(),
          cpu=next(s.split(":")[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
          logical_cpu=cpu,checks=len(pairs),arm_checks=len(pairs),tokens=tokens,ns_per_chained_call=time,instructions=instructions,arm=arm),indent=2))
