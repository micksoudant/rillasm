"""Direct AVX2 maps extracted from The Last Berth, including tiny tails."""
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
GAME=(ROOT/"demos/berth/tides.rk").read_text()
AVX2=(platform.system()=="Linux" and platform.machine()=="x86_64" and
      "avx2" in Path("/proc/cpuinfo").read_text().split())


def direct(src,unroll=4):
    return sp.check_output([ROOT/"rill","asm","-","--target","avx2",
                            "--backend","direct","--unroll",str(unroll)],
                           input=src,text=True,timeout=10)


# Include reversed conditions, unsigned near-misses, broadcast reuse and
# expressions that must keep a full predicate mask rather than a 0/1 result.
OTHER="""reverse xy:=y<=x?x-y:0
flipped xy:=x<y?0:x-y
wrap xy:=x>y?y-x:0
same xy:=x==y?x-y:0
bonus xy:=x>=y?x-y:1
complex xy:=x+1>y?x+1-y:0
reduce xy=x>y?x-y:0
scalar xk:=k>x?k-x:0
flag xk:=x+(k!=0)
gate xk:=k!=0?x:0
less xk:=x-(k==0)
nested xy:=x-((y!=0)!=0)
"""

CALLER=r"""
#include <assert.h>
#include <sys/mman.h>
#include <unistd.h>
#include "api.h"

static uint32_t *edge(void) {
    long page=sysconf(_SC_PAGESIZE);
    assert(page>=4096);
    char *p=mmap(0,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(p!=MAP_FAILED && !mprotect(p+page,page,PROT_NONE));
    return (uint32_t*)(p+page);
}

int main(void) {
    const uint32_t values[]={0,1,2,7,0x7fffffffu,0x80000000u,0xfffffffeu,UINT32_MAX};
    uint32_t *lhs=edge(), *rhs=edge(), *end=edge();
    for (unsigned n=0;n<=257;n++) {
        uint32_t *a=lhs-n, *b=rhs-n, *out=end-n;
        uint32_t sum=0;
        for (unsigned i=0;i<n;i++) {
            a[i]=values[(i+n)%8];
            b[i]=values[(i/8+n)%8];
            if (a[i]>b[i]) sum+=a[i]-b[i];
        }
        assert(rill_reduce(a,b,n)==sum);
#define CHECK(CALL,EXPECTED) do { \
    out[-1]=0x1234; \
    for (unsigned i=0;i<n;i++) out[i]=0x4567; \
    CALL; \
    assert(out[-1]==0x1234); \
    for (unsigned i=0;i<n;i++) assert(out[i]==(EXPECTED)); \
} while(0)
        CHECK(rill_damage(a,b,out,n), a[i]>b[i]?a[i]-b[i]:0);
        CHECK(rill_reverse(out,a,b,n), a[i]>b[i]?a[i]-b[i]:0);
        CHECK(rill_flipped(out,a,b,n), a[i]>b[i]?a[i]-b[i]:0);
        CHECK(rill_complex(out,a,b,n), a[i]+1>b[i]?a[i]+1-b[i]:0);
        CHECK(rill_wrap(out,a,b,n), a[i]>b[i]?b[i]-a[i]:0);
        CHECK(rill_same(out,a,b,n), 0);
        CHECK(rill_bonus(out,a,b,n), a[i]>=b[i]?a[i]-b[i]:1);
        CHECK(rill_nested(out,a,b,n), a[i]-(b[i]!=0));
        for (unsigned j=0;j<16;j++) {
            uint32_t k=j<8?j:values[j-8];
            CHECK(rill_sail(a,b,k,out,n), a[i]-((b[i]&k)!=0));
            CHECK(rill_scalar(out,a,k,n), k>a[i]?k-a[i]:0);
            CHECK(rill_flag(out,a,k,n), a[i]+(k!=0));
            CHECK(rill_gate(out,a,k,n), k? a[i]:0);
            CHECK(rill_less(out,a,k,n), a[i]-(k==0));
        }
    }
}
"""


class GameCodegen(unittest.TestCase):
    def test_select_and_nonzero(self):
        for unroll in (1,2,4,8):
            asm=direct(GAME,unroll)
            self.assertIn("vpminud",asm)
            self.assertNotIn("vpcmpeqd",asm)
            self.assertNotIn("vpblendvb",asm)
            self.assertIn("vmovq",asm)

    @unittest.skipUnless(AVX2,"requires Linux x86-64 AVX2")
    def test_guarded_results(self):
        source=GAME+"\n"+OTHER
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"api.h").write_text(sp.check_output([ROOT/"rill","header","-"],
                                                   input=source,text=True))
            (d/"caller.c").write_text(CALLER)
            for unroll in (1,2,4,8):
                (d/"lib.s").write_text(direct(source,unroll))
                sp.run(["gcc","-O2","-Werror","caller.c","lib.s","-o","caller"],
                       check=True,cwd=d,timeout=30)
                sp.run([d/"caller"],check=True,timeout=10)
