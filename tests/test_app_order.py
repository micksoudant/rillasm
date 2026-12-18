"""Portable order for direct calls, including effectful nested arguments."""
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"

CALLER = """
i32 n;
next():i32=++n;
pub shadow(i32 P):i32=score(create(P),create(P));
pub test():i32{
    n=0;
    if(pair(next(),next())!=12||n!=2)return 1;
    n=0;
    if(((pair))(++n,++n)!=12||n!=2)return 2;
    n=0;
    if(pair(n,n=7)!=7||n!=7)return 3;
    n=0;
    if(pair(pair(next(),next()),pair(next(),next()))!=154||n!=4)return 4;
    n=0;
    if(one_pack(next(),next())!=12||n!=2)return 5;
    n=0;
    u32 a[]={2,3};
    if(rill_pack(&a[next()-1],&a[next()-1],1)!=23||n!=2)return 6;
    if(n==3&&pair(next(),next()))return 7;
    if((n==2?7:pair(next(),next()))!=7||n!=2)return 8;
    if(shadow(9)!=18)return 9;
    n=0;
    for i:3{if(pair(next(),next())!=12+22*i)return 10;}
    if(pair(n++,n++)!=67||n!=8)return 11;
    if(narrow(257u+next(),next())!=110)return 12;
    if(!nonNull(0,next()))return 13;
    if(once(pair,next(),next())!=133)return 14;
    return 0;
}
pub main():i32=test();
"""

DEFS = """
rec P{i32 x;}
create(i32 x):P=P{x};
score(P a,b):i32=a.x+b.x;
pair(i32 a,b):i32=a*10+b;
narrow(u8 x,i32 y):i32=x*10+y;
nonNull(i32* p,i32 y):i32=!p&&y==11;
callback Pair(i32 a,b):i32;
once(Pair f,i32 a,b):i32=f(a,b);
"""


class Ordered(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        (self.d/"a.ra").write_text(CALLER)
        (self.d/"b.ra").write_text(DEFS)
        (self.d/"k.rk").write_text("pack(x,y):u32=x*10+y")
        self.args = [RILL,"app","a.ra","b.ra","k.rk"]

    def call(self,*args):
        return sp.check_output(args,cwd=self.d,timeout=20,text=True)

    def test_native(self):
        for flags in ([],["--dev"]):
            self.call(*self.args,"--emit","exe","-o","native",*flags)
            self.call("./native")
        out = self.call(*self.args,"--emit","c")
        self.assertNotIn("\0",out)
        self.call(*self.args[:2],"context","test","shadow",*self.args[2:])

    @unittest.skipUnless(all(shutil.which(x) for x in ("node","wasm-ld","clang")),"requires wasm32")
    def test_web(self):
        if "wasm32" not in self.call("clang","--print-targets"):
            self.skipTest("requires wasm32")
        for flags in ([],["--dev"]):
            self.call(*self.args,"--target","wasm32","--emit","obj","-o","w.o",*flags)
            self.call("wasm-ld","--no-entry","--export=test","w.o","-o","w.wasm")
            self.call("node","-e","const m=new WebAssembly.Module(require('fs').readFileSync('w.wasm'));"
                      "process.exit(new WebAssembly.Instance(m).exports.test())")

    def test_host_shadowing_and_pure_calls(self):
        (self.d/"host.ra").write_text("""
        host other(i32 a,b):i32;
        callback Func(i32 x,y):i32;
        i32 n;
        pub go():i32=other(++n,++n);
        pub plain(i32 a,b):i32=other(a,b);
        pub indirect(Func other):i32=other(1,2);
        """)
        code = self.call(RILL,"app","host.ra","--emit","c")
        self.assertIn("ra_arg",code)
        self.assertIn("return other(a,b);",code)
        self.assertIn("return other(1,2);",code)
        (self.d/"call.c").write_text("""
        int other(int a,int b){return 10*a+b;}
        extern int go(void);
        int main(void){return go()!=12;}
        """)
        self.call(RILL,"app","host.ra","--emit","obj","-o","h.o")
        self.call("gcc","call.c","h.o","-o","check")
        self.call("./check")
