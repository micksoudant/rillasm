"""Static member bounds follow declarations and stop at unknown expressions."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from app import translate
from app_context import query
from core import Error

TYPES = """
rec Hull{i32 slots[2],grid[3][4];}
type H=Hull;
type Ptr=H*;
rec Ship{H hulls[2]; Ptr spare;}
type S=Ship;
S fleet[4];
"""


class AppMembers(unittest.TestCase):
    def test_bad_member(self):
        for expr,token in (("fleet[0].hulls[0].slots[2]","2"),
                           ("(fleet[i].hulls)[2].slots[1]","2"),
                           ("&(fleet[2].hulls[2].slots[0])","2].slots"),
                           ("fleet[0].spare->grid[i][4]++","4"),
                           ("&(s.hulls[0].grid[3][0])","3"),
                           ("p->slots[-1]=0","-1"),
                           ("(*p).slots[2]","2"),
                           ("(**pp).slots[2]","2"),
                           ("p[i].grid[0][0x4]","0x4"),
                           ("(pp[0])->slots[+2]","+2"),
                           ("((s.hulls[i]).slots)[(2)]","(2)"),
                           ("&(p->slots[2]+1)","2"),
                           ("(fleet->hulls)->slots[2]","2")):
            with self.subTest(expr=expr):
                body = "f(S s,Ptr p,Ptr* pp,i32 i){\n"+expr+";}"
                units = [("types.ra",TYPES),("f.ra",body)]
                for run in (lambda:translate(units,[]),lambda:query(units,[],"f",True)):
                    with self.assertRaises(Error) as caught:
                        run()
                    err = caught.exception
                    self.assertEqual((err.code,err.file,err.line,err.column),
                                     ("E_APP","f.ra",2,expr.index(token)+1),expr)
                    self.assertIn("out of bounds",str(err))

    def test_scopes_and_unknown_lengths(self):
        src = """
            rec Wide{i32 slots[6];}
            H h;
            f(Ptr p,Wide w,i32 i){
                {Wide h;h.slots[5]=0;}
                i32* a=w.slots;a[5]=0;
                p[-1].slots[1]=0;
                p[i].slots[i]=0;
                (p->slots+1)[-1]=0;
                &((p->slots[2]));
                &fleet[3].hulls[1].grid[2][4];
            }
        """
        translate([("valid.ra",TYPES+src)],[])
        with self.assertRaisesRegex(Error,"'slots' with length 2"):
            translate([("bad.ra",TYPES+src+"g(){{Wide h;h.slots[2]=0;}h.slots[2]=0;}")],[])

    def test_pointer_alias_array(self):
        pre = TYPES+"H h; Ptr list[]={&h,&h};"
        for expr in ("list[2]->slots[0]","list[1]->slots[2]","list[1][0].slots[2]"):
            with self.subTest(expr=expr),self.assertRaisesRegex(Error,"length 2"):
                translate([("bad.ra",pre+"f(){"+expr+";}")],[])

    def test_native_and_source_location(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d)/"ship.ra"
            src.write_text(TYPES+"""
                pub main():i32{
                    Ptr p=&fleet[1].hulls[0];
                    fleet[0].spare=p;
                    p[1].grid[2][3]=42;
                    p->slots[1]=5;
                    return fleet[0].spare->slots[1]!=5||fleet[1].hulls[1].grid[2][3]!=42||
                           &((p->slots[2]))-p->slots!=2;
                }
            """)
            sp.run([ROOT/"rill","app","ship.ra","--emit","exe","-o","run"],
                   cwd=d,check=True,timeout=10)
            sp.run(["./run"],cwd=d,check=True,timeout=5)
            src.write_text(TYPES+"f(H* h){h->slots[2]=7;}")
            for target in ("wasm32","aarch64","x86-64"):
                p = sp.run([ROOT/"rill","app","ship.ra","--target",target,"--json"],
                           cwd=d,capture_output=True,text=True,timeout=10)
                self.assertEqual(p.returncode,1)
                err = json.loads(p.stderr)["error"]
                self.assertEqual((err["file"],err["code"],err["column"]),("ship.ra","E_APP",18))
