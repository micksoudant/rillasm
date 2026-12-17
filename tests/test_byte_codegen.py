"""Exercise SSE2 masks, byte boundaries and short buffers next to guard pages."""
import operator
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from core import Error, parse
from bytes_x86 import emit


def kernel(expr):
    return parse("main(x,!o):u8:="+expr)[0]


def cases():
    yield "x", lambda x:x
    yield "x<<(1+1)", lambda x:x<<2
    yield "x+(255+1)-x", lambda x:0
    yield "(255+1)==0?x:42", lambda x:x
    yield "251", lambda x:251
    yield "(51+23-44)^x", lambda x:30^x
    yield "0-x", lambda x:-x
    yield "x*(x+33)", lambda x:x*(x+33)
    yield "(x&15)*17", lambda x:(x&15)*17
    yield "(x>>6)*85", lambda x:(x>>6)*85
    yield "x<=101?x:101", lambda x:min(x,101)
    yield "x>177?x:177", lambda x:max(x,177)
    yield "x>128?x>219?7:x-1:x+1", lambda x:7 if x>219 else x-1 if x>128 else x+1
    yield "(x+3)*(x+3)+(x+3)", lambda x:(x+3)*(x+4)
    for k in (0,1,2,3,7,8,15,17,85,129,254,255):
        yield f"x*{k}", lambda x,k=k:x*k
        yield f"{k}*x", lambda x,k=k:x*k
        yield f"x>>{k}", lambda x,k=k:x>>(k&7)
        yield f"x<<{k}", lambda x,k=k:x<<(k&7)
    for cmp,test in [("==",operator.eq),("!=",operator.ne),("<",operator.lt),
                     ("<=",operator.le),(">",operator.gt),(">=",operator.ge)]:
        yield f"x{cmp}128", lambda x,test=test:int(test(x,128))
        yield f"(x{cmp}127)*219", lambda x,test=test:test(x,127)*219
        yield f"x{cmp}(x^199)?x|2:x&247", lambda x,test=test:(x|2) if test(x,x^199) else (x&247)


CALLER = r"""
#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>
typedef void Map(const uint8_t *,uint8_t *,uint64_t);
/*PROTOTYPES*/
static const struct { Map *map; uint8_t table[256]; } cases[] = {
/*CASES*/
};
static uint8_t *edge(size_t page) {
    uint8_t *a=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(a!=MAP_FAILED);
    assert(mprotect(a+page,page,PROT_NONE)==0);
    return a+page;
}
int main(void) {
    size_t page=sysconf(_SC_PAGESIZE);
    assert(page>513);
    uint8_t *src=edge(page), *dst=edge(page);
    for (unsigned j=0; j<sizeof cases/sizeof *cases; ++j) {
        for (unsigned n=0; n<=512; ++n) {
            uint8_t *x=src-n, *o=dst-n;
            o[-1]=41;
            for (unsigned i=0; i<n; ++i) {
                x[i]=(uint8_t)(i*151+n);
                o[i]=~cases[j].table[x[i]];
            }
            cases[j].map(x,o,n);
            assert(o[-1]==41);
            for (unsigned i=0; i<n; ++i) {
                assert(x[i]==(uint8_t)(i*151+n));
                assert(o[i]==cases[j].table[x[i]]);
            }
        }
    }
}
"""


class ByteCodegen(unittest.TestCase):
    def test_limit(self):
        for fn in (parse("f(x,!o):u8:=x")[0], kernel("x<<x"),
                   kernel("x"+"".join(f"+{i}" for i in range(1,18)))):
            with self.assertRaises(Error) as err:
                emit(fn)
            self.assertEqual(err.exception.code,"E_DIRECT")

    @unittest.skipUnless(platform.machine()=="x86_64", "requires x86-64 Linux")
    def test_guard_pages(self):
        asm, decls, entries = [], [], []
        for i,(expr,expected) in enumerate(cases()):
            # Give each test function its own private labels in this one object.
            name = f"map_{i}"
            generated = emit(kernel(expr))
            asm.append(generated.replace("rill_main",name).replace(".Lbyte_",f".L{name}_"))
            decls.append(f"extern Map {name};")
            values = ",".join(str(expected(x)&255) for x in range(256))
            entries.append("{"+name+",{"+values+"}},")
        asm.append('.section .note.GNU-stack,"",@progbits\n')
        caller = CALLER.replace("/*PROTOTYPES*/","\n".join(decls)).replace("/*CASES*/","\n".join(entries))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/"all.s").write_text("".join(asm))
            (d/"check.c").write_text(caller)
            sp.run(["gcc","-O2","check.c","all.s","-o","check"],cwd=d,check=True,timeout=30)
            sp.run(["./check"],cwd=d,check=True,timeout=30)
