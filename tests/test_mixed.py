"""Adding unrelated exports must preserve eligible stream code and the whole ABI."""
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
import unittest

RILL=Path(__file__).resolve().parents[1]/"rill"
X86=platform.system()=="Linux" and platform.machine()=="x86_64"
AVX2=X86 and "avx2" in Path("/proc/cpuinfo").read_text().split()
DOT="dot xy=x*y"
WIDE="extra(b):u8->u64=b*3+5"
ENERGY="u64=x*x"
MAP="main(src,!dst):u8:=255-src"

# Guard pages immediately after the source and destination catch vector overreads
# and overwrites. Run all exported functions through one independently linked caller.
CALLER=r"""
#include "api.h"
#include <assert.h>
#include <sys/mman.h>
#include <unistd.h>

static uint8_t *edge(void) {
    size_t page=sysconf(_SC_PAGESIZE);
    uint8_t *p=mmap(0,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(p!=MAP_FAILED && page>258);
    assert(mprotect(p+page,page,PROT_NONE)==0);
    return p+page;
}

int main(void) {
    uint8_t *end=edge(), *out_end=edge();
    uint32_t x[257], y[257];
    for (unsigned n=0; n<=257; ++n) {
        uint8_t *src=end-n, *dst=out_end-n;
        uint64_t energy=0, extra=0;
        uint32_t dot=0;
        dst[-1]=42;
        for (unsigned i=0; i<n; ++i) {
            src[i]=255-i;
            dst[i]=0x55;
            x[i]=i*2654435761u;
            y[i]=~x[i];
            dot+=x[i]*y[i];
            energy+=src[i]*src[i];
            extra+=src[i]*3+5;
        }
        assert(rill_dot(x,y,n)==dot);
#ifdef WIDE
        assert(rill_extra(src,n)==extra);
#endif
#ifdef MAP
        rill_main(src,dst,n);
        assert(dst[-1]==42);
        for (unsigned i=0; i<n; ++i) assert(dst[i]==255-src[i]);
#else
        assert(rill_main(src,n)==energy);
#endif
    }
}
"""


@unittest.skipUnless(X86,"requires Linux x86-64")
class Mixed(unittest.TestCase):
    def cli(self,src,cmd,*args):
        return sp.check_output([RILL,cmd,"-",*args],input=src,text=True,timeout=20)

    def test_native_dispatch(self):
        for main in (ENERGY,MAP):
            for target in ("x86-64","avx2"):
                flags=("--target",target)
                alone=self.cli(main,"asm",*flags,"--backend","direct")
                start=alone.index("rill_main:")
                body=alone[start:alone.index(".size rill_main,",start)]
                for src in (f"{main}\n{DOT}",f"{DOT}\n{WIDE}\n{main}"):
                    with self.subTest(target=target,src=src):
                        assembly=self.cli(src,"asm",*flags)
                        self.assertIn(body,assembly)
                        self.assertEqual(assembly.count("rill_main:"),1)
                        if target=="x86-64":
                            self.assertEqual(self.cli(src,"asm"),assembly)
                        else:
                            self.assertIn("vpmulld",assembly)
                        if target!="avx2" or AVX2:
                            self.caller(src,assembly,flags)

    def caller(self,src,assembly,flags):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/"api.h").write_text(self.cli(src,"header"))
            (d/"lib.s").write_text(assembly)
            (d/"caller.c").write_text(CALLER)
            defines=[]
            if WIDE in src:
                defines.append("-DWIDE")
            if MAP in src:
                defines.append("-DMAP")
            sp.run(["gcc","-O2","-Werror",*defines,"caller.c","lib.s","-o","caller"],
                   check=True,cwd=d,timeout=20)
            sp.run([d/"caller"],check=True,timeout=10)
            exe=d/"app"
            self.cli(src,"build",*flags,"-o",exe)
            data=b"\xff"*131073+bytes(range(256))
            expected=(bytes(255-x for x in data) if MAP in src else
                      f"{sum(x*x for x in data)}\n".encode())
            self.assertEqual(sp.check_output([exe],input=data,timeout=10),expected)

    def test_missing_gcc(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/"python3").symlink_to(sys.executable)
            def emit(src):
                return sp.run([RILL,"asm","-","--target","avx2"],
                              input=src,env=dict(os.environ,PATH=tmp),
                              text=True,capture_output=True,timeout=10)
            pair=f"{ENERGY}\n{DOT}"
            p=emit(pair)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertIn("rill_dot:",p.stdout)
            self.assertIn("rill_main:",p.stdout)
            # A missing toolchain must not silently drop the fallback export.
            p=emit(pair+"\n"+WIDE)
            self.assertEqual(p.returncode,1)
            self.assertEqual(p.stdout,"")
            self.assertIn("E_TOOLCHAIN",p.stderr)

    def test_strict_backends(self):
        pair=f"{DOT}\n{ENERGY}"
        avx=("--target","avx2")
        self.assertEqual(self.cli(pair,"asm",*avx,"--backend","direct"),
                         self.cli(pair,"asm",*avx))
        self.assertNotIn(".intel_syntax",self.cli(pair,"asm",*avx,"--backend","gcc"))
        self.assertNotIn(".intel_syntax",self.cli(pair,"asm","--target","portable"))
        # GCC must handle just the unsupported stream and leave dot direct.
        fallback=f":=x%7\n{DOT}"
        asm=self.cli(fallback,"asm",*avx)
        self.assertIn("rill_main:",asm)
        self.assertIn("vpmulld",asm)
        for src,target in ((pair,"x86-64"),(pair+"\n"+WIDE,"avx2"),(fallback,"avx2")):
            p=sp.run([RILL,"asm","-","--target",target,"--backend","direct"],
                     input=src,text=True,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,1)
            self.assertEqual(p.stdout,"")
            self.assertIn("E_DIRECT",p.stderr)
