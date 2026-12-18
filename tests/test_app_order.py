"""Portable order for direct and typed callback calls, including effectful nested arguments."""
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
    i32 error=checkCallbacks();if(error)return 20+error;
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
type Alias=Pair;
rec Box{Alias f;}
Alias selected;
other(i32 a,b):i32=100+pair(a,b);
replace():i32{selected=other;return next();}
callback Unary(i32 x):i32;
Unary current;
first(i32 a):i32=a;
second(i32 a):i32=a+20;
swap():i32{current=second;return 5;}
mask(Alias pair):i32=((pair))(next(),next());
index(i32 a,b):i32=a+b-3;
checkCallbacks():i32{
    n=0;
    if(mask(other)!=112)return 1;
    selected=pair;
    if(selected(replace(),next())!=34||selected(1,2)!=112)return 2;
    selected=pair;
    if(selected(0,replace())!=5)return 3;
    current=first;
    if(current(swap())!=5||current(2)!=22)return 4;
    Alias table[]={pair,other};
    n=0;
    if(table[index(next(),next())](next(),next())!=34||n!=4)return 5;
    n=0;
    if(table[next()-1](n,n)!=11||n!=1)return 6;
    Box boxes[2]={{pair},{other}};
    Box* p=boxes;
    n=0;
    if((p++)->f(next(),next())!=12||p!=boxes+1)return 7;
    if((boxes[1].f)(next(),next())!=134)return 8;
    Alias* ptr=table;
    if((*ptr)(next(),next())!=56)return 9;
    if(0&&table[next()](next(),next()))return 10;
    if(n!=6)return 11;
    Alias local=pair;
    if(local(local(next(),next()),next())!=789)return 12;
    n=0;
    if((--p)->f(next(),next())!=12||p!=boxes)return 13;
    if((ptr++)[0](next(),next())!=34||ptr!=table+1)return 14;
    if((&boxes[1])->f(next(),next())!=156)return 15;
    if((&local)[0](next(),next())!=78)return 16;
    n=0;
    if((&(*local))(next(),next())!=12)return 17;
    if((&*ptr)[0](next(),next())!=134)return 18;
    if((&*boxes[0].f)(next(),next())!=56)return 19;
    n=0;
    if(0[table](next(),next())!=12)return 20;
    if((1)[(boxes)].f(next(),next())!=134)return 21;
    n=0;
    if((next()-1)[table](n,next())!=12||n!=2)return 22;
    if(&2[table]!=&table[2])return 23;
    if(0[ptr](next(),next())!=134)return 24;
    if(0[table+1](3,4)!=134)return 25;
    return 0;
}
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

    def test_callback_errors(self):
        for bad in ("f(++n,++n,++n)", "f(++n)", "t[2](++n,++n)", "2[t](++n,++n)", "(-1)[(t)](1,2)"):
            (self.d/"bad.ra").write_text("callback F(i32 x,y):i32;F f,t[2];i32 n;"
                                         "pub fail():i32="+bad+";")
            r = sp.run([RILL,"app","bad.ra","--json"],cwd=self.d,capture_output=True,timeout=10)
            self.assertNotEqual(r.returncode,0)
            self.assertIn(b'"ok": false',r.stderr)
            self.assertNotIn(b"Traceback",r.stderr)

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
