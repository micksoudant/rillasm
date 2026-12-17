"""Language and release gates using the same front end as an agent."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"
GAME=ROOT/"demos/last-berth"
TRIALS=ROOT/"bench/application/trials"


class Application(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)

    def exe(self,src,*others):
        (self.d/"run.ra").write_text(src)
        sp.run([RILL,"app","run.ra",*others,"--emit","exe","-o","run"],cwd=self.d,
               timeout=30,check=True)
        return sp.run(["./run"],cwd=self.d,timeout=5).returncode

    def test_examples(self):
        example=(ROOT/"skills/rillasm/APP.md").read_text().split("```")[1]
        self.assertEqual(self.exe(example),0)
        self.assertEqual(self.exe((TRIALS/"ship.ra").read_text()),0)
        self.assertEqual(self.exe((TRIALS/"brush.ra").read_text(),TRIALS/"brush.rk"),0)

    def test_records_and_loops(self):
        self.assertEqual(self.exe("""
            rec Ship{i32 hull;u32 flags;}
            Ship fleet[3];
            enum{SHIP=2,END}
            heal(Ship* s){s->hull+=1;}
            count():i32{keep i32 calls;return ++calls;}
            pub main():i32{
                fleet[SHIP]=Ship{.hull=6,.flags=3};
                for i=1:END{heal(&fleet[i]);}
                i32 n=0;
                for(i32 i=2;i>=0;i--){n+=fleet[i].hull;}
                if(fleet[2].flags&2==0)return 5;
                switch(n){case 8:break;default:return 6;}
                if(count()!=1||count()!=2)return 7;
                return sizeof n!=4||fleet[2].hull!=7;
            }"""),0)

    def test_kernel_tail_and_wrap(self):
        (self.d/"k.rk").write_text("mul(a,b):u8=a*b\nsum(a,b):u8->u64=a*b\n")
        self.assertEqual(self.exe("""pub main():i32{
            u8 a[3]={255,3,7},b[3]={2,4,0};
            return one_mul(255,2)!=254||one_sum(255,2)!=510||
                   rill_sum(a,b,3)!=522||rill_sum(a,b,0)!=0;
        }""","k.rk"),0)

    def test_diagnostics(self):
        for bad in ["@", "#include <math.h>", "rec Empty{}", "pub f():i32=18446744073709551616;",
                    "bad(){i32 n=2,s=0;for i:n ++s;}", "bad(){i32 x=0;x=x++ + x++;}",
                    "pub bad(i32 x):i32=x/0;", "bad(){i32 a[1]={1,2};}",
                    "pub bad():i32=1<2<3;", "pub bad():i32=sizeof(i32)+1;"]:
            with self.subTest(bad=bad):
                (self.d/"bad.ra").write_text("f():i32=0;\r// sample\r"+bad+"\r")
                r=sp.run([RILL,"app","bad.ra","--json"],cwd=self.d,capture_output=True,
                         timeout=5,text=True)
                self.assertEqual(r.returncode,1)
                error=json.loads(r.stderr)["error"]
                self.assertEqual((error["file"],error["line"]),("bad.ra",3))

    def test_actual_game(self):
        units=[GAME/"app"/(name+".ra") for name in ("voyage","art","ui","api")]
        sp.run([RILL,"app",*units,GAME/"rules.rk",GAME/"pigment.rk","--emit","asm",
                "-o","game.s"],cwd=self.d,check=True,timeout=30)
        asm=(self.d/"game.s").read_text()
        self.assertIn("launch",asm)
        self.assertIn("paint",asm)

    def test_bounds_and_external_calls(self):
        self.assertEqual(self.exe("""
            pub main():i32{
                i32 n=3,i=2,s=0;
                for i=i:4{++s;}
                for n:n{s+=n;}
                for k:n{n=0;s+=k;}
                return s!=8;
            }"""),0)
        (self.d/"external.ra").write_text("host abs(i32 a):i32;pub test():i32=abs(-7);")
        sp.run([RILL,"app","external.ra","--emit","obj","-o","ext.o"],cwd=self.d,check=True)
        self.assertIn(b"abs",sp.check_output(["nm","-u","ext.o"],cwd=self.d))
