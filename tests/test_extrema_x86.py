"""Small and large unsigned values, ABI permutations and page-ending tails."""
import itertools
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import unittest

RILL=Path(__file__).resolve().parents[1]/"rill"


@unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 ABI")
class Clamp(unittest.TestCase):
    def test_extrema(self):
        with tempfile.TemporaryDirectory() as d:
            decls,calls=[],[]
            for i,order in enumerate(itertools.permutations(["!out","x","$k"])):
                args=",".join(order)
                for op,cmp in (("min","<"),("max",">")):
                    name=f"{op}_{i}"
                    decls.append(f"{name}({args}):u32:={op}("+("x,k" if i%2 else "k,x")+")")
                    calls.append(f'check({cmp},rill_{name}({args.replace("!","").replace("$","")},n));')
            Path(d,"test.rk").write_text("\n".join(decls))
            Path(d,"test.c").write_text(r"""
#define _GNU_SOURCE
#include <sys/mman.h>
#include <unistd.h>
#include <assert.h>
#include "api.h"
static uint32_t *end(void){
    int len=sysconf(_SC_PAGESIZE);
    char *p=mmap(0,len*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(p!=MAP_FAILED);
    assert(!mprotect(p+len,len,PROT_NONE));
    return (uint32_t*)(p+len);
}
#define check(op,call) do { \
    out[-1]=0x12345678; call; assert(out[-1]==0x12345678); \
    for(unsigned j=0;j<n;j++){assert(out[j]==(x[j] op k?x[j]:k));out[j]^=1;} \
} while(0)
int main(void){
    uint32_t *a=end(), *b=end();
    uint32_t edges[]={0,1,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff};
    for(unsigned n=0;n<258;n++){
        uint32_t *out=a-n,*x=b-n;
        for(unsigned j=0;j<n;j++)x[j]=j<7?edges[j]:n*7397u+j*2654435761u;
        for(unsigned i=0;i<8;i++){
            uint32_t k=i<7?edges[i]:n*347923091u;
"""+"\n".join(calls)+"\n}}}\n")
            def run(*cmd):
                return sp.check_output(cmd,cwd=d,timeout=20)
            run(RILL,"header","test.rk","-o","api.h")
            for u in (1,2,4,8):
                run(RILL,"obj","test.rk","--target","x86-64","--backend","direct",
                    "--unroll",str(u),"-o","test.o")
                run("gcc","-O2","test.c","test.o","-o","tester")
                run("./tester")

    def test_ineligible(self):
        for src in ("m xk:=min(k,x+1)","m(!o,x,$k):u16:=max(x,k)","m xk=max(x,k)",
                    "m xy:=min(x,y)","m xk:=min(x,7)","m xyk:=max(x,k)"):
            r=sp.run([RILL,"asm","-","--target","x86-64","--backend","direct"],
                     input=src,text=True,capture_output=True,timeout=5)
            self.assertEqual(r.returncode,1)
            self.assertIn("E_DIRECT",r.stderr)
