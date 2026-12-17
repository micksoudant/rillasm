"""Public native object, freestanding wasm32 object and WebAssembly module ABI."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
TIDES=ROOT/"demos/berth/tides.rk"
AVX2=platform.machine()=="x86_64" and "avx2" in Path("/proc/cpuinfo").read_text().split()
QEMU=shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")

# The same host code must link with native and wasm32 relocatable objects.
CALLER=r"""
#include "api.h"
int probe(void) {
    uint32_t cost[]={2,3,3}, skill[]={1,2,4}, out[7];
    uint32_t power[]={0,6,9,UINT32_MAX,0x80000000u,5};
    uint32_t guard[]={1,6,2,0,1,UINT32_MAX};
    for (unsigned n=0;n<=3;n++) {
        for (unsigned mask=0;mask<8;mask++) {
            out[n]=17;
            rill_sail(cost,skill,mask,out,n);
            if (out[n]!=17) return 1;
            for (unsigned i=0;i<n;i++)
                if (out[i]!=cost[i]-((mask>>i)&1)) return 2;
        }
    }
    for (unsigned n=0;n<=6;n++) {
        out[n]=42;
        rill_damage(power,guard,out,n);
        if (out[n]!=42) return 3;
        for (unsigned i=0;i<n;i++) {
            uint32_t expected=power[i]<guard[i]?0:power[i]-guard[i];
            if (out[i]!=expected) return 4;
        }
    }
    return 0;
}
#ifndef __wasm__
int main(void) { return probe(); }
#endif
"""

NODE=r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
function load(path) {
    const m = new WebAssembly.Module(fs.readFileSync(path));
    assert.deepEqual(WebAssembly.Module.imports(m), []);
    return new WebAssembly.Instance(m).exports;
}
assert.equal(load("linked.wasm").probe(), 0);
const {memory,__heap_base,rill_sail,rill_damage,rill_main}=load("api.wasm");
const p=__heap_base.value;
assert.equal(p%4,0);
memory.grow(3);
const words=new Uint32Array(memory.buffer,p,10);
words.set([2,3,3,1,2,4,0,0,0,99]);
for (let crew=0;crew<8;crew++) {
    rill_sail(p,p+12,crew,p+24,3n);
    assert.deepEqual([...words.slice(6)], [2-(crew&1),3-((crew>>1)&1),3-(crew>>2),99]);
}
rill_damage(p,p+12,p+24,3n);
assert.deepEqual([...words.slice(6)],[1,1,0,99]);
const n=131073;
new Uint8Array(memory.buffer,p,n).fill(255);
assert.equal(rill_main(p,0n),0n);
assert.equal(rill_main(p,BigInt(n)),65025n*BigInt(n));
"""


class Objects(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="rill obj ")
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        shutil.copy(TIDES,self.d/"map.rk")
        (self.d/"host.c").write_text(CALLER)

    def cli(self,*args,src="",env=None,status=0):
        p=sp.run([RILL,*args],input=src,text=True,cwd=self.d,capture_output=True,env=env,timeout=20)
        self.assertEqual(p.returncode,status,p)
        return p

    def tool(self,*argv):
        sp.run(argv,cwd=self.d,timeout=25,check=True)

    def native(self,flags=(),cc=("gcc",),runner=()):
        self.cli("header","map.rk","-o","api.h")
        self.cli("obj","map.rk","-o","tides.o","--against","map.rk",*flags)
        self.tool(*cc,"-O2","-Werror","host.c","tides.o","-o","play")
        self.tool(*runner,"./play")

    def test_inline(self):
        src=TIDES.read_text()+"\nbytes(x):u8->u64=x*x\nfloatdot(x,y):f32=x*y\n"
        src+="f(x,!out,$bias,y,$other):u32:=x+bias+other*0\n"
        self.cli("header","--inline","-","-o","api.h",src=src)
        self.assertIn("static inline void rill_sail", (self.d/"api.h").read_text())
        extra="""
#include "api.h"
int extra(void) {
    uint8_t x[]={255,255};
    float a[]={-1,1+0x1p-13f}, b[]={1,1-0x1p-13f};
    uint32_t v=3, out=0;
    rill_f(&v,&out,9,&v,1,1);
    if(out!=12) return 1;
    return rill_bytes(x,0)!=0 || rill_bytes(x,2)!=130050 ||
           rill_floatdot(a,b,2)!=0;
}
"""
        (self.d/"extra.c").write_text('#define v_bias i\n#define count 42\n#include "api.h"\n'+extra)
        (self.d/"host.c").write_text("int extra(void);\n"+CALLER.replace("return probe();","return probe() || extra();"))
        for opt in ["-O0","-O3"]:
            self.tool("gcc","-std=c11",opt,"-Wall","-Wextra","-Werror","-ffp-contract=off","host.c","extra.c","-o","play")
            self.tool("./play")
        for args in [("c","-"),("obj","-","-o","bad.o"),("header","-","--inline")]:
            self.assertIn("E_USAGE",self.cli(*args,"--inline",status=2,src=src).stderr)
        self.assertIn("E_ABI",self.cli("header","--inline","-","--against","map.rk",status=1,src=src).stderr)

    def test_native(self):
        self.native()
        self.native(("--target","portable","--backend","gcc"))

    def test_mixed_host_owns_main(self):
        # A stream object exports rill_main. It must not include the executable driver.
        src=TIDES.read_text()+"\nu64=x*x\n"
        self.cli("obj","-","-o","game.o",src=src)
        self.cli("header","-","-o","api.h",src=src)
        (self.d/"host.c").write_text(CALLER.split("#ifndef __wasm__")[0]+"""
int main(void) {
    uint8_t bytes[]={0,255,1};
    return probe() || rill_main(bytes,3)!=65026;
}
""")
        self.tool("gcc","-O2","-Werror","host.c","game.o","-o","play")
        self.tool("./play")

    @unittest.skipUnless(AVX2,"requires AVX2")
    def test_direct(self):
        self.native(("--target","avx2","--backend","direct","--unroll","2"))

    @unittest.skipUnless(QEMU and shutil.which("aarch64-linux-gnu-gcc"),"requires AArch64 GCC and QEMU")
    def test_cross(self):
        self.native(("--target","aarch64"),("aarch64-linux-gnu-gcc","-static"),(QEMU,))

    @unittest.skipUnless(all(shutil.which(x) for x in ("node","clang","wasm-ld")),
                         "requires Node, clang and wasm-ld")
    def test_wasm(self):
        if b"wasm32" not in sp.check_output(["clang","--print-targets"]):
            self.skipTest("clang lacks wasm32 support")
        self.cli("header","map.rk","-o","api.h")
        self.cli("obj","map.rk","--target","wasm32","-o","tides.o")
        self.tool("clang","--target=wasm32","-ffreestanding","-nostdlib","-O2",
                  "-Wl,--no-entry,--export=probe","host.c","tides.o","-o","linked.wasm")
        self.cli("wasm","-","-o","api.wasm",src=TIDES.read_text()+"\nu64=x*x\n")
        self.tool("node","-e",NODE)

        self.cli("header","map.rk","--inline","-o","api.h")
        self.tool("clang","--target=wasm32","-ffreestanding","-nostdlib","-O2","-ffp-contract=off",
                  "-Wl,--no-entry,--export=probe","host.c","-o","linked.wasm")
        self.tool("node","-e",NODE)

    def test_bad_arguments(self):
        for args in (("obj",),("wasm",),("wasm","-o","out","--target","wasm32"),
                     ("wasm","-o","out","--backend","auto"),("wasm","-o","out","--unroll","1"),
                     ("asm","--target","wasm32"),("obj","-o","out","--target","wasm32","--unroll","2"),
                     ("obj","-o","out","--target","wasm32","--backend","gcc")):
            with self.subTest(args=args):
                p=self.cli(args[0],"map.rk","--json",*args[1:],status=2)
                self.assertEqual(json.loads(p.stderr)["error"]["code"],"E_USAGE")
        self.assertFalse((self.d/"out").exists())

    def test_batch_and_protection(self):
        (self.d/"other.rk").write_text("f x=x")
        os.link(self.d/"other.rk",self.d/"alias")
        jobs=[["obj","map.rk","-o","map.rk"],["wasm","map.rk","-o","alias","--against","other.rk"],
              ["wasm","map.rk","-o","out","--against","other.rk"],["obj","map.rk"],
              ["obj","map.rk","-o","out"]]
        replies=self.cli("batch",src="".join(json.dumps(j)+"\n" for j in jobs),status=1)
        rows=[json.loads(line) for line in replies.stdout.splitlines()]
        self.assertEqual([r["error"]["code"] for r in rows[:-1]],["E_PATH","E_PATH","E_ABI","E_USAGE"])
        self.assertEqual(rows[-1],{"ok":True})
        self.assertEqual((self.d/"map.rk").read_bytes(),TIDES.read_bytes())
        self.assertEqual((self.d/"other.rk").read_text(),"f x=x")
        self.assertTrue((self.d/"out").stat().st_size)

    def test_missing_tool(self):
        (self.d/"python3").symlink_to(shutil.which("python3"))
        for cmd,args in (("wasm",[]),("obj",["--target","wasm32"])):
            p=self.cli(cmd,"map.rk","-o","missing","--json",*args,
                       env=dict(os.environ,PATH=str(self.d)),status=1)
            err=json.loads(p.stderr)["error"]
            self.assertEqual(err["code"],"E_TOOLCHAIN")
            self.assertIn("clang",err["message"])
            self.assertFalse((self.d/"missing").exists())

    def test_atomic_failure(self):
        # A compiler that partially writes its output must not corrupt a prior good file.
        stub=self.d/"clang"
        stub.write_text("""#!/bin/sh
while [ "$#" -gt 1 ]; do
    if [ "$1" = -o ]; then
        echo partial > "$2"
        break
    fi
    shift
done
echo 'test tool failed' >&2
exit 1
""")
        stub.chmod(0o700)
        for name in ("as","gcc"):
            (self.d/name).symlink_to(stub)
        env=dict(os.environ,PATH=str(self.d)+os.pathsep+os.environ["PATH"])
        out=self.d/"artifact"
        out.write_bytes(b"saved")
        files=set(self.d.iterdir())
        for cmd,args in (("obj",[]),("wasm",[]),("obj",["--target","wasm32"])):
            p=self.cli(cmd,"map.rk","-o","artifact","--json",*args,env=env,status=1)
            self.assertIn("test tool failed",json.loads(p.stderr)["error"]["message"])
            self.assertEqual(out.read_bytes(),b"saved")
            self.assertEqual(set(self.d.iterdir()),files)
