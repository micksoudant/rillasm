"""Private-to-author test harness. Run in an isolated directory with solution.ra."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

SUPPORT = {
    "vault": """i32 cursor;
pub reset(i32 x){cursor=x;}
pub consumed():i32=cursor;
draw():i32=cursor++%10;
fuse(i32 left,right):i32=left*17+right*3;
""",
    "order": """i32 cursor;
pub reset(i32 x){cursor=x;}
pub consumed():i32=cursor;
next():i32=cursor++;
join(i32 a,b,c):i32=a*113+b*13+c*7;
""",
    "log": """rec Entry{u8 age,limit;} Entry logbook[8];
i32 cursor;
pub reset(i32 x){cursor=x;for i:8{logbook[i]=Entry{u8(x+i*29),u8(11+x*3+i*37)};}}
pub consumed():i32=cursor;
readPort():i32=cursor++;
leg(i32 from,to):i32=from*17-to*5;
"""
}


def expected(task):
    for x in range(256):
        if task=="vault":
            d = [(x+i)%10 for i in range(4)]
            code = 17*(17*d[0]+3*d[1])+3*(17*d[2]+3*d[3])
            yield (-1,x,code,x+4,int((x+17)%256%5==0))
        elif task=="order":
            yield (x*133+27,x+3,int((x+13)%256<7))
        else:
            n = x%11
            s = sum((x+2*i)*17-(x+2*i+1)*5 for i in range(n))
            for d in (0,1,128,255):
                total = sum((x+29*i+d)%256<(11+3*x+i*37)%256 for i in range(8))
                yield (s,x+2*n,total,total)


def hosts(task):
    if task=="vault":
        decl = "int unlock(int),blink(unsigned char);"
        calls = 'int a=unlock(0);int b=consumed();int c=unlock(1); printf("%d %d %d %d %d\\n",a,b,c,consumed(),blink(x));'
        node = 'e.reset(x);rows.push([e.unlock(0),e.consumed(),e.unlock(1),e.consumed(),e.blink(x)])'
    elif task=="order":
        decl = "int ticket(void),rolled(unsigned char);"
        calls = 'int a=ticket(); printf("%d %d %d\\n",a,consumed(),rolled(x));'
        node = 'e.reset(x);rows.push([e.ticket(),e.consumed(),e.rolled(x)])'
    else:
        decl = "int sail(int),overdue(unsigned char);"
        calls = '''int a=sail(x%11);
        int delta[]={0,1,128,255};
        for(int i=0;i<4;i++){int b=overdue(delta[i]);
          printf("%d %d %d %d\\n",a,consumed(),b,overdue(delta[i]));}'''
        node = '''e.reset(x);let a=e.sail(x%11);
        for(let d of [0,1,128,255])rows.push([a,e.consumed(),e.overdue(d),e.overdue(d)])'''
    c = '#include <stdio.h>\nvoid reset(int);int consumed(void);'+decl+'''
    int main(void){for(int x=0;x<256;x++){reset(x);'''+calls+'}}'
    js = '''const e=new WebAssembly.Instance(new WebAssembly.Module(
        require("fs").readFileSync("w.wasm"))).exports,rows=[];
        for(let x=0;x<256;x++){'''+node+'''}
        console.log(rows.map(r=>r.join(" ")).join("\\n"))'''
    return c,js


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
