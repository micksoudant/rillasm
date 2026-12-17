"""Unsigned extrema spelling, validation and native results."""
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from core import Error, parse
import emit


class Extrema(unittest.TestCase):
    def test_names_precedence_and_width(self):
        # Only the parenthesized spellings are special, including in float code.
        def lane(body):
            return parse("min(min,$max):u16="+body)[0].lane
        self.assertEqual(lane("max (min,max)"),lane("min>max?min:max"))
        self.assertEqual(lane("1+min(max,min)*2"),lane("1+((max<min?max:min)*2)"))
        self.assertEqual(lane("max(min>max?1:2,3<4?5:6)").args[1].value,5)
        self.assertEqual(parse("max(min,max):f32=min+max")[0].lane.kind,"+")
        for w in (8,16,32,64):
            mask = (1<<w)-1
            def expr(body):
                return parse(f"f(x):u{w}="+body)[0].lane
            self.assertEqual(expr("min(0-1,2)"),expr("2"))
            self.assertEqual(expr("max(0-1,2)"),expr(str(mask)))
            self.assertEqual(expr("max(x,x)"),expr("x"))
            self.assertEqual(expr("min(7,x+2)"),expr("min(x+2,7)"))
            self.assertEqual(expr("max(x+1,x+1)"),expr("x+1"))
        fn = parse("f(x):u8->u64=min(x*x,256)")[0]
        self.assertEqual((fn.width,fn.lane.width,fn.lane.args[0].width),("u8","u64","u64"))

    def test_saturated_bounds(self):
        for bits in (8,16,32,64):
            hi = (1<<bits)-1
            def lane(expr):
                return parse(f"f(x):u{bits}="+expr)[0].lane
            for op,cmp,bound,expected in (("min","<",0,0),("max",">",hi,hi),
                                          ("min","<",hi,"x"),("max",">",0,"x")):
                for a,b in (("x",bound),(bound,"x")):
                    for expr in (f"{op}({a},{b})",f"{a}{cmp}{b}?{a}:{b}"):
                        self.assertEqual(lane(expr),lane(str(expected)),expr)
        # 255 is not the upper bound after widening a byte input.
        self.assertEqual(parse("u64=min(x*x,255)")[0].lane.kind,"min")

    def test_input_bounds(self):
        for w,t in ((8,16),(8,64),(16,32),(32,64)):
            high = (1<<w)-1
            def lane(expr):
                return parse(f"f(x,$k):u{w}->u{t}="+expr)[0].lane
            for value,limit in (("x",high),("k",high),("x*k",high**2),("x*x",high**2)):
                self.assertEqual(lane(f"min({limit},{value})"),lane(value))
                self.assertEqual(lane(f"max({value},{limit})"),lane(str(limit)))
                self.assertEqual(lane(f"min({value},{limit-1})").kind,"min")
            self.assertEqual(lane(f"min(x+1,{high})").kind,"min")
        for value,limit in (("x",255),("x*x",65025)):
            for form in (f"min({value},{limit})", f"{value}<{limit}?{value}:{limit}"):
                for target in ("x86-64","avx2"):
                    def asm(s):
                        return emit.assemble(parse("u64="+s),target,"direct",4)
                    self.assertEqual(asm(form),asm(value))
            self.assertEqual(parse(f"g(x):u64=min({value},{limit})")[0].lane.kind,"min")

    def test_reject(self):
        for body in ("min()", "min(x)", "max(,x)", "min(x,)", "max(x,0,x)",
                     "min(x 1)", "max(x,1", "min(x,1))", "min(x,z)", "min(x,o)",
                     "max(x,256)", "min(0,x/0)", "x/max(1,2)", "min(x,1)?0:1",
                     "min(x>1>2,3)", "Min(x,1)", "abs(x)"):
            with self.subTest(body=body), self.assertRaises(Error):
                parse("f(x,!o):u8:="+body)
        for t in ("f32","f64"):
            for name in ("min","max"):
                with self.assertRaises(Error) as err:
                    parse(f"f(x):{t}={name}(x,1)")
                self.assertEqual((err.exception.code,err.exception.column),("E_EXPR",10))
        for n in (96,97):
            source = "f x="+"min("*n+"x"+",1)"*n
            if n==96:
                parse(source)
            else:
                with self.assertRaisesRegex(Error,"nesting"):
                    parse(source)

    def test_equivalent_assembly(self):
        for prefix,target,ops in ((":=","x86-64",("pminub","pmaxub")),
                                  ("f x:=","avx2",("vpminud","vpmaxud"))):
            for form,select,op in (("min(x,201)","x<=201?x:201",ops[0]),
                                   ("max(x,133)","x>133?x:133",ops[1])):
                a,b = parse(prefix+form),parse(prefix+select)
                self.assertEqual(a,b)
                asm = emit.assemble(a,target,"direct",4)
                self.assertEqual(asm,emit.assemble(b,target,"direct",4))
                self.assertIn(op,asm)

    def test_stream(self):
        data = bytes(range(256))*257
        expected = bytes(max(37,min((x+1)&255,191)) for x in data)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"clip.rk"
            src.write_text(":=max(37,min(x+1,191))")
            for backend in ("auto","gcc"):
                actual = sp.check_output([ROOT/"rill","run",src,"--backend",backend],
                                         input=data,timeout=20)
                self.assertEqual(actual,expected)

    @unittest.skipUnless(platform.machine()=="x86_64" and
                         "avx2" in Path("/proc/cpuinfo").read_text().split(),"requires AVX2")
    def test_avx2_results(self):
        fns = parse("clip xyk:=min(max(x,k),y)\nscore xyk=max(min(x,y),k)")
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/"api.h").write_text(emit.header(fns))
            (d/"lib.s").write_text(emit.assemble(fns,"avx2","direct",4))
            (d/"caller.c").write_text(r"""
#include "api.h"
#include <assert.h>
int main(void) {
    uint32_t x[257], y[257], out[258], k=0x80000000u;
    uint32_t total=0;
    for (unsigned n=0; n<=257; ++n) {
        if (n) {
            unsigned i=n-1;
            x[i]=i%5 ? i*2654435761u : k;
            y[i]=i%3 ? ~x[i] : UINT32_MAX-i;
            uint32_t m=x[i]<y[i]?x[i]:y[i];
            total+=m>k?m:k;
        }
        out[n]=17;
        rill_clip(out,x,y,k,n);
        assert(out[n]==17);
        for (unsigned i=0; i<n; ++i) {
            uint32_t m=x[i]>k?x[i]:k;
            assert(out[i]==(m<y[i]?m:y[i]));
        }
        assert(rill_score(x,y,k,n)==total);
    }
}
""")
            sp.run(["gcc","-O2","caller.c","lib.s","-o","caller"],cwd=d,check=True,timeout=20)
            sp.run([d/"caller"],cwd=d,check=True,timeout=10)
