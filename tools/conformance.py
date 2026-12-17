"""Run functional, never timing, checks for native and cross-compiled targets."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
sys.path.insert(0,str(ROOT/"skills/rillasm/scripts"))
import build

CALLER="""#include "api.h"
#include <stdio.h>
int main(void){
    uint32_t a[263],b[263],out[263];
    for(uint32_t i=0;i<263;i++){a[i]=0xffffffffu-i; b[i]=i*12347u;}
    for(uint32_t n=0;n<=257;n++){
        uint32_t sum=0;
        out[n+1]=123;
        rill_mix(out+1,a+1,b+1,19,n);
        if(out[n+1]!=123) return 1;
        for(uint32_t i=1;i<=n;i++){
            sum+=a[i]*b[i];
            if(out[i]!=a[i]*19u+b[i]) return 2;
        }
        if(rill_dot(a+1,b+1,n)!=sum) return 3;
    }
    uint8_t bytes[]={0,1,2,3,4,5,6,7,8};
    if(rill_wire((rl_buf){bytes,9})!=UINT64_C(0x0807060504030201)) return 4;
    uint16_t endian=1;
    puts(*(uint8_t*)&endian ? "little" : "big");
    return 0;
}
"""
SMOKE="""@record
class Item:
    tag:u8
    n:i64
def bump(a:Span[Item]): a[0].n+=1
def main():
    a=Item(3)
    v=span(a,1,2)
    a[1].n=-8
    bump(v)
    print(a[1].n//3)
    print(a[1].n%3)
    x:u16=65535
    print(x*x)
    b=buffer(65)
    for i in range(64): b[i+1]=u8(i*4)
    print(mask(get(b,1)))
    print(match(get(b,1),252))
    save32(b,1,67305985)
    print(load16(b,2))
    print(u64(1)<<65)
    return 0
"""
def out(*cmd,data=b""):
    return sp.check_output(cmd,input=data,timeout=60)

def version(*cmd):
    return out(*cmd).decode().splitlines()[0]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def fixtures(d):
    src=d/"checks.rill"
    src.write_text(SMOKE)
    yield src,[],b"",b"-2\n-1\n1\n18446744069414584320\n9223372036854775808\n770\n2\n"
    yield ROOT/"examples/demo.rill",[],b"",b"884\n12\n"
    stream=bytes(range(256))*1025+b"tail\n"
    for file in ("lines","scan"):
        yield ROOT/f"examples/{file}.rill",[],stream,b"1026\n"
    apps=ROOT/"apps"
    projects=ROOT/"examples/projects"
    yield apps/"base64.rill",["-w0"],stream,base64.b64encode(stream)
    yield apps/"base64.rill",["-d"],base64.b64encode(stream),stream
    for app,cmd,args in [("wc",["wc","-lwc"],[]),("grep",["grep","-aFc","abc"],["abc"]),
                         ("cut",["cut","-d,","-f2"],["-d,","-f2"]),
                         ("factor",["factor"],[])]:
        data=b"42 65535 18446744073709551615\n" if app=="factor" else b"a,b,abc\nno\nabc\0\n"*9000
        yield apps/(app+".rill"),args,data,out(*cmd,data=data)
    raw=b"ab\x00c"*10001
    yield apps/"unlz4.rill",[],out("lz4","-q","-c","-BI",data=raw),raw
    jpeg=out("cjpeg","-quality","79","-grayscale",data=b"P5\n16 16\n255\n"+bytes(range(256)))
    yield apps/"gray.rill",[],jpeg,out("djpeg","-strict","-grayscale","-dct","int","-pnm",data=jpeg)
    for folder in (apps,projects):
        data=b"P6\n# rgb\n7 3\n255\n"+bytes(range(63))
        yield folder/"transpose.rill",[],data,out("pamflip","-transpose",data=data)
        data=b"P4\n17 5\n"+bytes(range(15))
        yield folder/"life.rill",[],data,out("pbmlife",data=data)
        yield folder/"weather.rill",[],b"Z;1.0\nA;-1.0\nZ;1.1\nA;-1.1",b"{A=-1.1/-1.0/-1.0, Z=1.0/1.1/1.1}\n"

def main():
    import os
    os.environ["LC_ALL"]="C"
    os.environ.pop("POSIXLY_CORRECT",None)
    parser=argparse.ArgumentParser()
    parser.add_argument("targets",nargs="*",default=[build.DEFAULT,"portable"])
    args=parser.parse_args()
    report=dict(host=platform.system()+"/"+platform.machine(),python=platform.python_version(),
                version=version(RILL,"--version"),skips=["SDL3 graphics requires host libraries"],
                fixtures=[],targets={})
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        lib=d/"lib.rill"
        lib.write_text((ROOT/"examples/kernels.rill").read_text()+"\ndef wire(b:buf)->u64: return load64(b,1)\n")
        (d/"call.c").write_text(CALLER)
        out(RILL,"header",lib,"-o",d/"api.h")
        cases=list(fixtures(d))
        for src,argv,data,expected in cases:
            report["fixtures"].append(dict(name=str(src.relative_to(ROOT)) if src.is_relative_to(ROOT) else src.name,
                args=argv,input=sha(data),output=sha(expected)))
        for target in args.targets:
            mac=target=="macos-arm64"
            run=[] if mac else build.runner(target)
            cc=["zig","cc","-target","aarch64-macos","-O3","-std=c11","-ffp-contract=off","-Wno-parentheses-equality"] if mac else [build.compiler(target)]
            flags=[] if mac else [*build.FLAGS,*build.TARGET[target]]
            if run: flags.append("-static")
            row=report["targets"][target]=dict(
                compiler=version("zig","version") if mac else version(cc[0],"--version"),
                triple="aarch64-macos" if mac else version(cc[0],"-dumpmachine"),
                execution="link only" if mac else version(run[0],"--version") if run else "native",
                flags=cc[1:]+flags,passed=[],linked=[])
            def compile_src(src,exe,caller=False):
                if mac or caller:
                    code=d/("gen.c" if mac else "gen.s")
                    out(RILL,"c" if mac else "asm",src,"--target","portable" if mac else target,"-o",code)
                    out(*cc,*flags,code,*([d/"call.c"] if caller else []),"-o",exe)
                else:
                    out(RILL,"build",src,"--target",target,"-o",exe)
                fmt=version("file","-b",exe)
                if mac and "Mach-O 64-bit arm64 executable" not in fmt:
                    raise RuntimeError(fmt)
                if target=="aarch64" and "ARM aarch64" not in fmt:
                    raise RuntimeError(fmt)
            exe=d/"abi"
            compile_src(lib,exe,True)
            row["abi"]="linked"
            if not mac:
                endian=out(*run,exe).decode().strip()
                if endian!="little": raise RuntimeError(endian)
                row.update(abi="258 lengths plus wire load passed",byte_order=endian)
            built={}
            for i,(src,argv,data,expected) in enumerate(cases):
                if src not in built:
                    built[src]=d/f"test{i}"
                    compile_src(src,built[src])
                row["linked"].append(i)
                if not mac:
                    actual=out(*run,built[src],*argv,data=data)
                    if actual!=expected: raise ValueError((target,i,src,len(actual),actual[:80]))
                    row["passed"].append(i)
            print(target,row["abi"],len(row["linked"]),"linked",len(row["passed"]),"passed",file=sys.stderr)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
