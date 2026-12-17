"""Public CLI and independently authored C calls. No compiler internals."""
from pathlib import Path
import platform
import shutil
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1] / "rill"
X86 = platform.machine() == "x86_64"
AVX2 = X86 and "avx2" in Path("/proc/cpuinfo").read_text().split()
QEMU = shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")

U32 = """\
left ykx=(x>=k)*y
right ykx=y*(x>=k)
blend ykx:=x<k?y:x==k?0:y+1
scaled($factor,x,!dest,$bias,unused):u32:=factor*x+bias
shift xy=(x<<y)^(x>>y)
"""

OTHER = """\
clip($low,x,!dst,$high):u8:=x<low?low:x>high?high:x
hits xk=x==k
equal(x,$k):u8=x==k
wide(x,$s):u16=(x*x)>>s
rotate(x,!dst,$s):u64:=(x<<s)|(x>>(0-s))
single(x,y):f32=x*y
doublep(x,y):f64=x*y
"""

CALLER = r"""
#include "api.h"
#include <assert.h>
#include <stdint.h>
#include <string.h>

// The compiler must reject a generated prototype that conflicts with the caller.
typedef uint32_t U;
U rill_left(const U *, U, const U *, uint64_t);
U rill_right(const U *, U, const U *, uint64_t);
void rill_blend(U *, const U *, U, const U *, uint64_t);
void rill_scaled(U, const U *, U *, U, const U *, uint64_t);
U rill_shift(const U *, const U *, uint64_t);
#ifndef U32_ONLY
void rill_clip(uint8_t, const uint8_t *, uint8_t *, uint8_t, uint64_t);
U rill_hits(const U *, U, uint64_t);
uint8_t rill_equal(const uint8_t *, uint8_t, uint64_t);
uint16_t rill_wide(const uint16_t *, uint16_t, uint64_t);
void rill_rotate(const uint64_t *, uint64_t *, uint64_t, uint64_t);
float rill_single(const float *, const float *, uint64_t);
double rill_doublep(const double *, const double *, uint64_t);
#endif

int main(void) {
    uint32_t x[257], y[257], tmp[259];
    const uint32_t k = 0x80000000u;
    for (unsigned i=0; i<257; ++i) {
        x[i] = i%3 ? i*2654435761u : k;
        y[i] = UINT32_MAX-i;
    }
    for (unsigned n=0; n<=257; ++n) {
        uint32_t masked=0, shifted=0;
        for (unsigned i=0; i<n; ++i) {
            if (x[i]>=k) masked += y[i];
            unsigned bits = y[i]%32;
            shifted += (x[i]<<bits)^(x[i]>>bits);
        }
        assert(rill_left(y,k,x,n)==masked);
        assert(rill_right(y,k,x,n)==masked);
        assert(rill_shift(x,y,n)==shifted);
        memset(tmp, 0x55, sizeof tmp);
        rill_blend(tmp+1,y,k,x,n);
        assert(tmp[0]==0x55555555 && tmp[n+1]==0x55555555);
        for (unsigned i=0; i<n; ++i)
            assert(tmp[i+1]==(x[i]==k ? 0 : y[i]+(x[i]>k)));
        memset(tmp, 0x55, sizeof tmp);
        rill_scaled(9,x,tmp+1,19,y,n);
        assert(tmp[0]==0x55555555 && tmp[n+1]==0x55555555);
        for (unsigned i=0; i<n; ++i) assert(tmp[i+1]==x[i]*9+19);
    }
#ifndef U32_ONLY
    uint8_t bytes[257], output[257];
    memset(bytes, 99, sizeof bytes);
    assert(rill_equal(bytes,99,257)==1);
    for (unsigned i=0; i<257; ++i) bytes[i]=(uint8_t)i;
    rill_clip(23,bytes,output,129,257);
    for (unsigned i=0; i<257; ++i)
        assert(output[i]==(bytes[i]<=23 ? 23 : bytes[i]>=129 ? 129 : bytes[i]));
    assert(rill_hits(x,k,257)==86);
    uint16_t half[] = {65535,65534,256,255};
    assert(rill_wide(half,17,4)==32514);
    uint64_t words[] = {1,UINT64_MAX,0x8000000000000001ULL}, dest[3];
    rill_rotate(words,dest,65,3);
    assert(dest[0]==2 && dest[1]==UINT64_MAX && dest[2]==3);
    // In-order accumulation loses the unit. A fused final pair would give -eps^2.
    float a[] = {0x1p30f,1,-0x1p30f,-1,1+0x1p-23f}, b[]={1,1,1,1,1-0x1p-23f};
    double c[] = {0x1p60,1,-0x1p60,-1,1+0x1p-52}, d[]={1,1,1,1,1-0x1p-52};
    assert(rill_single(a,b,1)==a[0] && rill_single(a,b,5)==0);
    assert(rill_doublep(c,d,1)==c[0] && rill_doublep(c,d,5)==0);
#endif
}
"""


class Native(unittest.TestCase):
    def exercise(self, target, backend="auto", unroll=4, runner=()):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            direct = backend == "direct"
            (d/"lib.rk").write_text(U32 if direct else U32+OTHER)
            (d/"caller.c").write_text(CALLER)

            def run(*args):
                sp.run(args, cwd=d, check=True, timeout=30)

            run(RILL, "header", "lib.rk", "-o", "api.h")
            for line in (d/"lib.rk").read_text().splitlines():
                name = line.partition("(")[0].split()[0]
                self.assertIn("rill_"+name+"(", (d/"api.h").read_text())
            run(RILL, "asm", "lib.rk", "--target", target, "--backend", backend,
                "--unroll", str(unroll), "-o", "lib.s")
            flags = ["-DU32_ONLY"] if direct else []
            if direct:
                self.assertIn("ymm", (d/"lib.s").read_text())
            cc = ["aarch64-linux-gnu-gcc","-static"] if runner else ["gcc"]
            run(*cc, "-O2", "-std=c11", "-Werror", *flags, "caller.c", "lib.s", "-o", "test")
            run(*runner, "./test")

    def test_portable(self):
        self.exercise("portable", "gcc")

    @unittest.skipUnless(X86, "requires x86-64")
    def test_x86(self):
        self.exercise("x86-64")

    @unittest.skipUnless(AVX2, "requires AVX2")
    def test_avx2_auto(self):
        self.exercise("avx2")

    @unittest.skipUnless(AVX2, "requires AVX2")
    def test_avx2_direct(self):
        for unroll in (1, 2, 4, 8):
            with self.subTest(unroll=unroll):
                self.exercise("avx2", "direct", unroll)

    @unittest.skipUnless(X86 and QEMU and shutil.which("aarch64-linux-gnu-gcc"),
                         "requires AArch64 GCC with static libraries and QEMU")
    def test_arm(self):
        self.exercise("aarch64", runner=(QEMU,))
