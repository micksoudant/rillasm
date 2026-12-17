"""Check the direct x86 sum of squares against unbounded Python and a C oracle."""
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
DEMO=ROOT/"demos/energy.rk"
X86=platform.system()=="Linux" and platform.machine()=="x86_64"

AVX2=X86 and "avx2" in Path("/proc/cpuinfo").read_text().split()

GUARD=r"""
#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>
#include "energy.h"

static void check(uint8_t *input, unsigned n, unsigned pattern) {
    uint64_t expected=0;
    for (unsigned i=0;i<n;++i) {
        uint64_t value=pattern ? 255 : (i*197+19)&255;
        input[i]=value;
        expected+=value*value;
    }
    assert(rill_main(input,n)==expected);
}

int main(void) {
    long page=sysconf(_SC_PAGESIZE);
    assert(page>=4096);
    size_t bytes=page*80;
    uint8_t *p=mmap(0,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(p!=MAP_FAILED);
    uint8_t *end=p+bytes-page;
    assert(mprotect(end,page,PROT_NONE)==0);
    assert(mprotect(p,page,PROT_NONE)==0);
    unsigned centers[]={65536,66051,131072,262144};
    for (unsigned pattern=0;pattern<=1;pattern++) {
        for (unsigned n=0;n<=513;n++) {
            check(end-n,n,pattern);
            check(p+page,n,pattern);
        }
        for (unsigned k=0;k<sizeof centers/sizeof *centers;k++)
            for (unsigned n=centers[k]-33;n<=centers[k]+33;n++)
                check(end-n,n,pattern);
    }
    assert(munmap(p,bytes)==0);
}
"""


class Energy(unittest.TestCase):
    def test_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            cases=[[],["--backend","gcc"]]
            if AVX2:
                cases.append(["--target","avx2"])
            for flags in cases:
                exe=Path(tmp)/"app"
                sp.run([RILL,"build",DEMO,"-o",exe,*flags],check=True,timeout=20)
                for data in (b"",b"\xff",bytes(range(256))*257,b"\xff"*131073):
                    expected=sum(x*x for x in data)
                    self.assertEqual(sp.check_output([exe],input=data,timeout=5),f"{expected}\n".encode())

    @unittest.skipUnless(X86,"requires Linux x86-64 SSE2")
    def test_direct(self):
        def assembly(source,backend="direct"):
            return sp.check_output([RILL,"asm","-","--backend",backend],
                                   text=True,input=source,timeout=10)
        default=assembly(DEMO.read_text(),"auto")
        self.assertIn("pmaddwd",default)
        for src in ("u64=x*x","main(b):u8->u64=b*b","u64=(x+0)*(1*x)"):
            self.assertEqual(assembly(src),default)
        for src in ("u64=x*(x+1)","u64=x*x*x","u64=x*255"):
            result=sp.run([RILL,"asm","-","--backend","direct"],input=src,text=True,
                          capture_output=True,timeout=10)
            self.assertNotEqual(result.returncode,0)
            self.assertIn("E_DIRECT",result.stderr)
            self.assertEqual(assembly(src,"auto"),assembly(src,"gcc"))

    @unittest.skipUnless(X86,"requires Linux x86-64")
    def test_avx_dispatch(self):
        def assembly(src,*flags):
            return sp.check_output([RILL,"asm","-",*flags],text=True,input=src,timeout=10)
        avx=("--target","avx2")
        default=assembly(DEMO.read_text(),*avx)
        self.assertIn("vpmaddwd",default)
        self.assertIn("vzeroupper",default)
        self.assertNotIn("ymm",assembly(DEMO.read_text()))
        self.assertEqual(default,assembly("main(b):u8->u64=b*b",*avx,"--backend","direct","--unroll","4"))
        for src in ("u64=x*(x+1)","u64=x*x*x","u64=x*255"):
            self.assertEqual(assembly(src,*avx),assembly(src,*avx,"--backend","gcc"))
        for src in ("u64=x", "u64=x>>7"):
            self.assertEqual(assembly(src,*avx),assembly(src))

    @unittest.skipUnless(X86,"requires Linux x86-64 SSE2")
    def test_boundaries(self):
        self.guard()

    @unittest.skipUnless(AVX2,"requires AVX2")
    def test_avx_boundaries(self):
        for u in (1,2,4,8):
            with self.subTest(unroll=u):
                self.guard("--target","avx2","--unroll",str(u))

    def guard(self,*flags):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"guard.c").write_text(GUARD)
            sp.run([RILL,"header",DEMO,"-o",d/"energy.h"],check=True,timeout=10)
            sp.run([RILL,"asm",DEMO,"--backend","direct",*flags,"-o",d/"energy.s"],check=True,timeout=10)
            sp.run(["gcc","-O2","-std=c11","guard.c","energy.s","-o","guard"],cwd=d,
                   check=True,timeout=20)
            sp.run([d/"guard"],check=True,timeout=10)
