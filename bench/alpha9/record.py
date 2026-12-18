"""Measure the cost of ordering record arguments on x86-64 Linux, GCC."""
from pathlib import Path
import subprocess as sp
import tempfile
import sys

RILL = Path(__file__).resolve().parents[2]/"rill"
SOURCE = """rec Data{i32 v[WIDTH];}
callback Merge(Data a,b):i32;
host fetch(i32* p):Data;
pub go(Merge f,i32* p):i32{BODY}
"""
HOST = """#include <stdint.h>
typedef struct{int32_t v[WIDTH];} Data;
Data fetch(int32_t* p){Data d={0};d.v[0]=++*p;return d;}
int32_t combine(Data a,Data b){return 10*a.v[0]+b.v[0];}
extern int32_t go(int32_t (*)(Data,Data),int32_t*);
int main(void){int32_t n=0;return go(combine,&n)!=12||n!=2;}
"""

with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    for width in (2,16,128,1024):
        (p/"host.c").write_text(HOST.replace("WIDTH",str(width)))
        for opt in ("-O1","-O3"):
            result = []
            for compiler,body in ((Path(sys.argv[1]).resolve(),
                    "Data a=fetch(p),b=fetch(p);return f(a,b);"),
                    (RILL,"return f(fetch(p),fetch(p));")):
                (p/"call.ra").write_text(SOURCE.replace("WIDTH",str(width)).replace("BODY",body))
                code = sp.check_output([compiler,"app","call.ra","--emit","c"],cwd=d)
                (p/"call.c").write_bytes(code)
                sp.run(["gcc","-std=c11","-fwrapv",opt,"-fstack-usage","-c","call.c"],cwd=d,check=True)
                sp.run(["gcc",opt,"call.o","host.c","-o","run"],cwd=d,check=True)
                sp.run(["./run"],cwd=d,check=True,timeout=5)
                stack = (p/"call.su").read_text().split()[1:]
                text = sp.check_output(["size","call.o"],cwd=d,text=True).splitlines()[1].split()[0]
                result.append(((p/"call.o").read_bytes(),text,*stack))
            a,b = result
            print(4*width,opt,*a[1:],*b[1:],"same" if a[0]==b[0] else "changed")
