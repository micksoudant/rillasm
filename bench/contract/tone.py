"""Reproduce the literal-first compact comparison with a binary32 oracle."""
from pathlib import Path
import hashlib
import json
import random
import shutil
import struct
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
RILL=HERE.parents[1]/"rill"
BEFORE=Path(sys.argv[1]).resolve()/"rill"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def f32(n):
    return struct.unpack("<f",struct.pack("<f",n))[0]


def tone(x):
    a=f32(1-x)
    b=f32(1-f32(a*a))
    c=f32(0.25+f32(0.75*b))
    return 0.0 if c<0 else min(1.0,c)


def measure(d):
    src=(HERE/"tone.rill").read_bytes()
    def emit(tool,cmd,text,*args):
        return sp.check_output([tool,cmd,"-",*args],input=text,cwd=d)
    before=emit(BEFORE,"compact",src)
    after=emit(RILL,"compact",src)
    if before!=src or after!=src.replace(b":f32=",b"="):
        raise ValueError("unexpected compaction")
    rejected=sp.run([BEFORE,"check","-","--json"],input=after,cwd=d,capture_output=True)
    if rejected.returncode!=1 or json.loads(rejected.stderr)["error"]["code"]!="E_MISMATCH":
        raise ValueError("missing control rejection")
    js="""const tok=require("js-tiktoken"),out={};
    for(const k of ["o200k_base","cl100k_base"]){
      const t=tok.getEncoding(k);
      out[k]=process.argv.slice(1).map(s=>t.encode(s).length);
    }
    console.log(JSON.stringify(out))"""
    counts=json.loads(sp.check_output(["node","-e",js,before.decode(),after.decode()],cwd=HERE))
    rng=random.Random(741)
    values=[-1.,-0.,0.,1.,2.,3.,2**-24,2**-25,1-2**-24,1+2**-23]
    values.extend(f32(rng.uniform(-0.5,2.5)) for _ in range(65536))
    data=b"".join(struct.pack("<f",x) for x in values)
    expected=b"".join(struct.pack("<f",tone(x)) for x in values)
    result=dict(baseline="71198c5",explicit=digest(before),compact=digest(after),tokens=counts,
                cases=len(values),input=digest(data),output=digest(expected),assembly={})
    (d/"caller.c").write_text("""#include <stdio.h>
extern float rill_tone(float);
int main(void) {
    float x;
    while (fread(&x,4,1,stdin)==1) {
        float y=rill_tone(x);
        if (fwrite(&y,4,1,stdout)!=1) return 1;
    }
    return ferror(stdin)!=0;
}
""")
    for target in ("x86-64","aarch64"):
        arm=target=="aarch64"
        variants=[(BEFORE,before),(RILL,before),(RILL,after)]
        def identical(cmd):
            outputs=[emit(tool,cmd,s,"--target",target) if cmd=="asm" else emit(tool,cmd,s)
                     for tool,s in variants]
            if len(set(outputs))!=1:
                raise ValueError((cmd,target))
            return outputs[0]
        if b"float rill_tone(float v_x);" not in identical("header"):
            raise ValueError("ABI drift")
        asm=identical("asm")
        result["assembly"][target]=digest(asm)
        (d/"tone.s").write_bytes(asm)
        cc=["aarch64-linux-gnu-gcc","-static"] if arm else ["gcc"]
        sp.run([*cc,"-O2","caller.c","tone.s","-o","test"],cwd=d,check=True)
        runner=[shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if arm else []
        if sp.check_output([*runner,"./test"],input=data,cwd=d,timeout=20)!=expected:
            raise ValueError((target,"binary32 mismatch"))
    return result


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp)),indent=2))
