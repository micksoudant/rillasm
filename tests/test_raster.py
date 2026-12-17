"""Checked 2D fills. Validate output and pre-write failure independently of SDL."""
import random
from pathlib import Path
import shutil
import signal
import struct
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
SOURCE=b"""def paint(b:buf,s,w,c:u32,p,h):fill32(b,s,w,c,p,h)
"""
CALLER=b"""
#include <sys/mman.h>
int main(int argc, char **argv) {
    unsigned char data[524];
    uint64_t args[6];
    while (fread(args,sizeof(args),1,stdin)==1) {
        unsigned char *p=data;
        if (argc==2) {
            FILE *f=fopen(argv[1],"r+b");
            if (!f) return 1;
            p=mmap(NULL,sizeof data,PROT_READ|PROT_WRITE,MAP_SHARED,fileno(f),0);
            if (p==MAP_FAILED) return 2;
        }
        memset(p,0x55,sizeof data);
        rill_paint((rl_buf){p+1,args[0]},args[1],args[2],args[3],args[4],args[5]);
        if (fwrite(p,sizeof data,1,stdout)!=1) return 3;
    }
    return ferror(stdin)!=0;
}
"""


class Raster(unittest.TestCase):
    def test_fill(self):
        rng=random.Random(38491)
        maximum=2**64-1
        records=[(0,0,maximum,7,0,0),(0,0,0,7,0,maximum),(11,2,0,7,0,10),
                 (519,0,129,0xabc123ab,maximum,1),(519,128,1,0xdeadbeef,1,1)]
        for _ in range(5000):
            w=rng.randint(1,20)
            p=rng.randint(w,32)
            h=rng.randint(1,(129-w)//p+1)
            used=w+(h-1)*p
            start=rng.randint(0,129-used)
            records.append((4*(start+used)+rng.randrange(4),start,w,rng.getrandbits(32),p,h))
        src=bytearray()
        expected=bytearray()
        for rec in records:
            n,start,w,c,p,h=rec
            src.extend(struct.pack("<6Q",*rec))
            frame=bytearray([85])*524
            if w and h:
                for row in range(h):
                    x=1+(start+row*p)*4
                    frame[x:x+w*4]=c.to_bytes(4,"little")*w
            expected.extend(frame)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            for cc,runner in [("gcc",[]),("aarch64-linux-gnu-gcc",["qemu-aarch64-static"])]:
                if runner:
                    runner=[shutil.which("qemu-aarch64-static") or "qemu-aarch64"]
                    if not shutil.which(cc) or not shutil.which(runner[0]): continue
                code=sp.check_output([RILL,"c","-","--target","aarch64" if runner else "x86-64"],input=SOURCE)
                for opt in ([],["-U__BYTE_ORDER__"]):
                    sp.run([cc,"-O3","-static",*opt,"-x","c","-","-o",d/"exe"],input=code+CALLER,check=True)
                    got=sp.check_output([*runner,d/"exe"],input=src,timeout=10)
                    self.assertTrue(got==expected,(cc,opt))
                    if runner: continue
                    for start,w,p,h in [(129,0,1,0),(128,1,1,1),(127,2,2,1),(0,2,1,2),
                                        (0,1,0,1),(0,1,maximum,2),(0,1,2,maximum),
                                        (1,maximum,maximum,1),(0,4,125,2),(maximum,1,1,1)]:
                        out=d/"frame"
                        out.write_bytes(bytes(524))
                        res=sp.run([d/"exe",out],input=struct.pack("<6Q",515,start,w,7,p,h),
                                   cwd=d,capture_output=True,timeout=3)
                        self.assertEqual(res.returncode,-signal.SIGILL,(start,w,p,h))
                        self.assertEqual(out.read_bytes(),bytes([85])*524)

    def test_types_and_arity(self):
        for args in ("0,1,2,3","0,1,2,3,4,5","0,1,2,3,u8(1)","0,1,4294967296,1,1"):
            p=sp.run([RILL,"check","-"],input=f"def f(b:buf):fill32(b,{args})".encode(),capture_output=True)
            self.assertEqual(p.returncode,1)
            self.assertIn(b"E_",p.stderr)
