"""Public replay harness kept outside individual trial folders during authoring."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

COMMON = """i32 cursor;
pub consumed():i32=cursor;
mix(i32 a,b):i32=17*a-5*b;
alt(i32 a,b):i32=b*11+a;
"""
SUPPORT = {
    "ports": COMMON+"""callback Map(i32 a,b):i32;
rec Port{Map send;}
Port pool[8];
gather():i32{for i:8{pool[i].send=(cursor+i)%3?alt:mix;}return cursor++;}
pub reset(i32 x){cursor=x;for i:8{pool[i].send=(x+i)&1?mix:alt;}}
pub run(i32 x):i32=flush(pool,x%9);
pub control(u8 x,y):i32=alarm(x,y);
""",
    "radio": COMMON+"""callback Decode(i32 a,b):i32;
Decode radio[2];
read():i32{if(cursor%3){radio[0]=alt;radio[1]=mix;}else{radio[0]=mix;radio[1]=alt;}return cursor++%10;}
pub reset(i32 x){cursor=x;}
pub run(i32 x):i32=tune(x);
pub control(u8 x,y):i32{u64 v=area(u16(x*257),u16(x*257));return y?i32(v>>16):i32(v&65535);}
""",
    "dispatch": COMMON+"""callback Mix(i32 a,b):i32;
take():i32=cursor++;
pub reset(i32 x){cursor=x;}
pub run(i32 x):i32=route(x&1?mix:alt,x);
pub control(u8 x,y):i32=span(x,y);
""",
    "switch": COMMON+"""callback Op(i32 a,b):i32;
Op active;
pull():i32{active=cursor%3?alt:mix;return cursor++;}
pub reset(i32 x){cursor=x;active=x&1?mix:alt;}
pub run(i32 x):i32=batch(x%9);
pub control(u8 x,y):i32=low(x,y);
"""
}


def expected(task):
    for x in range(256):
        if task=="ports":
            result = 0
            for i in range(x%9):
                a = x+2*i
                use_mix = x%2 if i==0 else (a-1+i)%3==0
                result += 17*a-5*(a+1) if use_mix else 11*(a+1)+a
            yield result,x+2*(x%9),int(2*x>255),int(x>0)
            continue
        if task=="radio":
            def folded(y):
                v = (x*257)**2
                return v>>16 if y else v%65536
            a,b = (x+1)%10,(x+2)%10
            use_mix = (x%3==0)==(x%2==0)
            yield -1,x,folded(0),folded(255)
            yield 17*a-5*b if use_mix else 11*b+a,x+3,folded(0),folded(255)
            continue
        c = x
        if task=="dispatch":
            yield -1,x,2*x,255+x
        result = 0
        use_mix = x%2
        for _ in range(x%9 if task=="switch" else 1):
            result += 17*c-5*(c+1) if use_mix else 11*(c+1)+c
            use_mix = (c+1)%3==0
            c += 2
        if task=="dispatch":
            yield result,c,2*x,255+x
        else:
            yield result,c,int(2*x%256<9),int((255+x)%256<9)


def hosts(task):
    c = """#include <stdio.h>
    void reset(int);int consumed(void),run(int),control(unsigned char,unsigned char);
    int main(void){for(int x=0;x<256;x++){reset(x);
    for(int i=START;i<=1;i++){int v=run(i?(x?x:256):0);
    printf("%d %d %d %d\\n",v,consumed(),control(x,x),control(x,255));}}}"""
    js = """const e=new WebAssembly.Instance(new WebAssembly.Module(
        require("fs").readFileSync("w.wasm"))).exports,rows=[];
        for(let x=0;x<256;x++){e.reset(x);
        for(let i=START;i<=1;i++)rows.push([e.run(i?(x||256):0),e.consumed(),e.control(x,x),e.control(x,255)])}
        console.log(rows.map(r=>r.join(" ")).join("\\n"))"""
    if task=="radio":
        c,js = (src.replace("control(x,x)","control(x,0)") for src in (c,js))
    if task in ("switch","ports"):
        return c.replace("START","1").replace("x?x:256","x"),js.replace("START","1").replace("x||256","x")
    return c.replace("START","0"),js.replace("START","0")


def check(rill,task,source,mode=()):
    rill = Path(rill).resolve()
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        def run(*cmd):
            return sp.run(cmd,cwd=d,check=True,text=True,capture_output=True,timeout=20).stdout
        c,js = hosts(task)
        (path/"host.c").write_text(c)
        (path/"supplied.ra").write_text(SUPPORT[task])
        (path/"solution.ra").write_text(source)
        run(rill,"app","supplied.ra","solution.ra","--emit","obj","-o","n.o",
            "--also-wasm","w.o","--json",*mode)
        run("gcc","host.c","n.o","-o","native")
        run("wasm-ld","--no-entry","--export-all","w.o","-o","w.wasm")
        ref = list(expected(task))
        for name,out in (("native",run("./native")),("wasm",run("node","-e",js))):
            rows = [tuple(map(int,r.split())) for r in out.splitlines()]
            if len(rows)!=len(ref):
                return name+" output length mismatch"
            for i,(a,b) in enumerate(zip(ref,rows)):
                if a!=b:
                    return f"{name} row {i} expected {a} got {b}"
        return "PASS"


if __name__=="__main__":
    try:
        answer = check(sys.argv[1],sys.argv[2],Path("solution.ra").read_text())
    except sp.CalledProcessError as e:
        answer = (e.stderr or "exec failed").strip()[:500]
    print(answer)
