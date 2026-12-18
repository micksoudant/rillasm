"""Black-box checks of byte streams, widened arithmetic and the exported C ABI."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"
X86 = platform.machine()=="x86_64"
QEMU = shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")

LIBRARY = """\
plain(x,y):u8=x*y
shorter(x,y):u8->u16=x*y
medium(x):u8->u32=x<<24
wide($k,x):u8->u64=k*x
word(x):u16->u32=x*x
big(x):u16->u64=(x*x)<<16
full(x,y):u32->u64=x*y
dot xy=x*y
"""

CALLER = r"""
#include "api.h"
#include <assert.h>
uint8_t rill_plain(const uint8_t *,const uint8_t *,uint64_t);
uint16_t rill_shorter(const uint8_t *,const uint8_t *,uint64_t);
uint32_t rill_medium(const uint8_t *,uint64_t);
uint64_t rill_wide(uint8_t,const uint8_t *,uint64_t);
uint32_t rill_word(const uint16_t *,uint64_t);
uint64_t rill_big(const uint16_t *,uint64_t);
uint64_t rill_full(const uint32_t *,const uint32_t *,uint64_t);

int main(void) {
    uint8_t b[257];
    uint16_t h[257];
    uint32_t w[257];
    uint64_t bytes=0, squares=0, halves=0, words=0;
    for (unsigned i=0; i<257; ++i) {
        b[i]=255-i;
        h[i]=65535-i*191;
        w[i]=UINT32_MAX-i*2654435761u;
    }
    assert(rill_plain(b,b,1)==1);
    assert(rill_shorter(b,b,1)==65025);
    for (unsigned n=0; n<=257; ++n) {
        if (n) {
            unsigned i=n-1;
            bytes+=b[i];
            squares+=(uint64_t)b[i]*b[i];
            halves+=(uint64_t)h[i]*h[i];
            words+=(uint64_t)w[i]*w[i];
        }
        assert(rill_shorter(b,b,n)==(uint16_t)squares);
        assert(rill_medium(b,n)==(uint32_t)(bytes<<24));
        assert(rill_wide(255,b,n)==bytes*255);
        assert(rill_word(h,n)==(uint32_t)halves);
        assert(rill_big(h,n)==halves<<16);
        assert(rill_full(w,w,n)==words);
        assert(rill_dot(w,w,n)==(uint32_t)words);
    }
}
"""

GUARD = r"""
#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>
uint64_t rill_main(const uint8_t *,uint64_t);

int main(void) {
    long page=sysconf(_SC_PAGESIZE);
    assert(page>=1024);
    uint8_t *p=mmap(0,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(p!=MAP_FAILED);
    uint8_t *end=p+page;
    assert(mprotect(end,page,PROT_NONE)==0);
    for (unsigned n=0; n<=513; ++n) {
        uint8_t *input=end-n;
        uint64_t expected=0;
        for (unsigned i=0; i<n; ++i) {
            input[i]=(i*73+n)&255;
            expected+=input[i]>127;
        }
        assert(rill_main(input,n)==expected);
    }
}
"""


class Widen(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)

    def compile(self,command,src,*flags):
        return sp.check_output([RILL,command,"-",*flags],cwd=self.d,input=src,text=True,timeout=20)

    def test_signature(self):
        base=self.d/"base.rk"
        base.write_text("u64=x>127")
        named="main(x):u8->u64=x==255"
        self.assertEqual(self.compile("header",base.read_text()),self.compile("header",named))
        abi=json.loads(self.compile("check",named,"--against",base,"--json"))["abi"]
        self.assertIn("uint64_t rill_main(",abi["main"])
        for old,new in (("u64=x",":=x"),("a(x):u8->u64=x","a(x):u8=x"),
                        ("a(x):u8->u64=x","a(x):u8->u32=x"),("a(x):u8->u64=x","a(x):u16->u64=x")):
            base.write_text(old)
            p=sp.run([RILL,"check","-","--against",base,"--json"],input=new,
                     text=True,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,1)
            self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_ABI")

    def test_reject(self):
        invalid=("u64=", "u64=y", "u64=18446744073709551616", "u64=x/0",
                 "u32=x", "u64=x\n:=x", "u64=x\nmain(x):u8->u64=x",
                 "main(x):u8->u32=x", "main(x):u16->u64=x", "main(x,y):u8->u64=x",
                 "f(x):u8>u64=x", "f(x):u8->u8=x", "f(x):u32->u16=x",
                 "f(x):f32->f64=x", "f(x):u8->f64=x", "f(x):u8->u16=65536",
                 "f(x,!o):u8->u16:=x", "f($x):u8->u64=x")
        jobs=[]
        for i,src in enumerate(invalid):
            name=f"{i}.rk"
            (self.d/name).write_text(src)
            jobs.append(json.dumps(["check",name]))
        p=sp.run([RILL,"batch"],cwd=self.d,input="\n".join(jobs)+"\n",
                 text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,1,p.stderr)
        rows=p.stdout.splitlines()
        self.assertEqual(len(rows),len(invalid))
        for src,row in zip(invalid,rows):
            self.assertFalse(json.loads(row)["ok"],src)

    def test_stream(self):
        data=bytes((73*i+3)&255 for i in range(2*65536+37))
        exe=self.d/"app"
        for backend in ("auto","gcc"):
            self.compile("build","u64=x>127","--backend",backend,"-o",exe)
            for n in (0,1,15,16,17,255,256,257,65535,65536,65537,len(data)):
                prefix=data[:n]
                expected=sum(x>127 for x in prefix)
                self.assertEqual(sp.check_output([exe],input=prefix,timeout=5),f"{expected}\n".encode())
            if Path("/dev/full").exists():
                with open("/dev/full","wb") as out:
                    self.assertNotEqual(sp.run([exe],input=b"x",stdout=out,timeout=5).returncode,0)
            # Reading a directory fails. A failed read must not emit a partial count.
            fd=os.open(self.d,os.O_RDONLY)
            try:
                failed=sp.run([exe],stdin=fd,capture_output=True,timeout=5)
            finally:
                os.close(fd)
            self.assertNotEqual(failed.returncode,0)
            self.assertEqual(failed.stdout,b"")
        for src,buf,expected in (("u64=x*x",b"\xff"*131073,65025*131073),
                                 ("u64=x<256",data,len(data)),
                                 ("u64=0-x",b"\x01",2**64-1),
                                 ("u64=x<<63",b"\x01",2**63),
                                 ("u64=x<<63",b"\x01"+bytes(65535)+b"\x01",0),
                                 ("dot xy=x*y\nmain(b):u8->u64=b",data,sum(data))):
            path=self.d/"main.rk"
            path.write_text(src)
            self.assertEqual(sp.check_output([RILL,"run",path],input=buf,timeout=10),
                             f"{expected}\n".encode(),src)

    @unittest.skipUnless(X86,"requires SSE2")
    def test_direct(self):
        data=bytes(range(256))*257+b"\xff"*37+b"\x7f\x80\x00"
        for expr,oracle in (("x",lambda x:x),("x==0",lambda x:x==0),("x!=255",lambda x:x!=255),
                            ("x<128",lambda x:x<128),("x<=127",lambda x:x<=127),
                            ("x>254",lambda x:x>254),("x>=1",lambda x:x>=1),
                            ("127<x",lambda x:x>127),("0<=x",lambda x:1),
                            ("256==x",lambda x:0),("x>256",lambda x:0),
                            ("18446744073709551615",lambda x:2**64-1)):
            self.compile("build","u64="+expr,"--backend","direct","-o","app")
            expected=sum(map(oracle,data))%(2**64)
            self.assertEqual(sp.check_output([self.d/"app"],input=data,timeout=5),
                             f"{expected}\n".encode(),expr)
        self.compile("asm","u64=x>127","--backend","direct","-o","count.s")
        (self.d/"guard.c").write_text(GUARD)
        sp.run(["gcc","-O2","guard.c","count.s","-o","guard"],cwd=self.d,check=True,timeout=20)
        sp.run([self.d/"guard"],check=True,timeout=5)

    @unittest.skipUnless(X86,"requires SSE2")
    def test_high_bit(self):
        def asm(expr):
            return self.compile("asm","u64="+expr,"--backend","direct")
        high=asm("x>127")
        self.assertIn("psrlw",high)
        for expr in ("x>>7","x>>71","x/128","127<x","x>=128","128<=x"):
            self.assertEqual(asm(expr),high)
        for expr in ("x>>6","x>>(x+7)","(x+256)>>7"):
            p=sp.run([RILL,"asm","-","--backend","direct"],input="u64="+expr,
                     text=True,capture_output=True,timeout=10)
            self.assertIn("E_DIRECT",p.stderr)

    @unittest.skipUnless(X86,"requires SSE2")
    def test_distance(self):
        def asm(expr,target="x86-64"):
            return self.compile("asm","u64="+expr,"--backend","direct","--target",target)
        direct = asm("x>37?x-37:37-x")
        self.assertIn("psadbw",direct)
        for expr in ("max(x,37)-min(37,x)","37>=x?37-x:x-37",
                     "(x>37)*(x-37)+(x<37)*(37-x)","(x-37)*(2*(x>=37)-1)",
                     "x+37-2*(37+(x-37)*(x<37))","(x<<64)>37?x-37:37-x"):
            self.assertEqual(asm(expr),direct,expr)
        self.assertEqual(asm("x<37?37-x:x-37","avx2"),direct)
        for k in (0,1,37,128,254,255):
            (self.d/"sum.s").write_text(asm(f"x<{k}?{k}-x:x-{k}"))
            guard = GUARD.replace("input[i]>127",f"input[i]>{k}?input[i]-{k}:{k}-input[i]")
            (self.d/"test.c").write_text(guard)
            sp.run(["gcc","-O2","test.c","sum.s","-o","guard"],cwd=self.d,check=True)
            sp.run([self.d/"guard"],check=True,timeout=5)

    @unittest.skipUnless(X86,"requires SSE2")
    def test_distance_fallback(self):
        base="(x>37?x-37:37-x)"
        for expr in (base+"+(x==73)",base+"+(x==255)","x>37?37-x:x-37",
                     "max(x,37)-min(x,38)","256-x",base+"+1"*12+"-12"):
            src="u64="+expr
            result=sp.run([RILL,"asm","-","--backend","direct"],input=src,text=True,
                          capture_output=True,timeout=10)
            self.assertNotEqual(result.returncode,0,expr)
            self.assertIn("E_DIRECT",result.stderr)
            self.assertEqual(self.compile("asm",src),self.compile("asm",src,"--backend","gcc"))
        for expr in (base+"/0",base+"+(x<0?bad:x)",base+"+(x%0)"):
            result=sp.run([RILL,"asm","-"],input="u64="+expr,text=True,capture_output=True,timeout=10)
            self.assertNotEqual(result.returncode,0,expr)
            self.assertNotIn("Traceback",result.stderr)

    def library(self,target):
        (self.d/"caller.c").write_text(CALLER)
        self.compile("header",LIBRARY,"-o","api.h")
        self.compile("asm",LIBRARY,"--target",target,"-o","lib.s")
        arm=target=="aarch64"
        cc=["aarch64-linux-gnu-gcc","-static"] if arm else ["gcc"]
        runner=[QEMU] if arm else []
        sp.run([*cc,"-O2","-std=c11","-Werror","caller.c","lib.s","-o","test"],
               cwd=self.d,check=True,timeout=30)
        sp.run([*runner,self.d/"test"],check=True,timeout=10)

    def test_library(self):
        self.library("portable")
        if X86 and "avx2" in Path("/proc/cpuinfo").read_text().split():
            self.library("avx2")

    @unittest.skipUnless(X86 and QEMU and shutil.which("aarch64-linux-gnu-gcc"),
                         "requires AArch64 GCC with static libraries and QEMU")
    def test_arm(self):
        self.library("aarch64")
