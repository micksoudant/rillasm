"""Queries share application parsing and scope rules. They never run a host compiler."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from core import Error, parse
from app_context import query


class Context(unittest.TestCase):
    def lookup(self,text,name,others=(),kernels=()):
        result = query([("a.ra",text),*others],kernels,name,True)
        self.assertTrue(result.endswith("\n"))
        reply = json.loads(result)
        self.assertTrue(reply["ok"])
        return reply

    def dependencies(self,text,name):
        return {r["name"] for r in self.lookup(text,name)["dependencies"]}

    def test_exact_bodies_and_direct_references(self):
        src = ('type T=i32;rec R{T f;}R ship;\r\n'
               'host log(str text,...);\r\n'
               'first(T x):T{log("} ; f( \\" ",x); // ghost()\r\n'
               ' return next(ship.f)+x;} second():T=next(4);')
        units = [("a.ra",src),("lib.ra","ghost():T=1;\nnext(T x):T=x+ghost();")]
        reply = json.loads(query(units,[],("second","first","first"),True))
        self.assertEqual([r["name"] for r in reply["targets"]],["second","first"])
        self.assertEqual(reply["targets"][1]["source"],
                         src[src.index("first"):src.index(" second")].replace("\r\n","\n"))
        self.assertEqual([r["name"] for r in reply["dependencies"]],["T","R","ship","log","next"])
        self.assertEqual(reply["dependencies"][-1],dict(kind="function",name="next",
                         signature="next(T x):T",file="lib.ra",line=2))
        plain = query(units,[],("first","second"),False)
        self.assertIn("// a.ra:3\nfirst",plain)
        self.assertIn("// lib.ra\n2 next(T x):T\n",plain)
        self.assertNotIn("x+ghost",plain)
        self.assertNotIn("ghost()",plain)

    def test_compact_is_lexical(self):
        body = 'pub\n  f(i32 x):i32{\n // details\n str s="  // a  b  "; // text\n return x+ +x;\n}'
        plain = query([("a.ra",body)],[],"f",False)
        self.assertEqual(plain,'// a.ra:1\npub\nf(i32 x):i32{\n\nstr s="  // a  b  ";\nreturn x+ +x;\n}\n')
        self.assertEqual(self.lookup(body,"f")["targets"][0]["source"],body)

    def test_scope_and_fields(self):
        src = """i32 x,y,z,i,j,k,n,m;
                 rec R{i32 x;} R r;
                 f(i32 y){R a=R{.x=y}; R* b=&r; a.x=b->x;
                     keep i32 z; for i:n{a.x=i;}
                     for(i32 j=0;j<5;++j){z+=j;}
                     if(y)i32 k=2;else i32 k=3;}
                 g(){for m:m{r.x=m;} {i32 i;} i=3; if(n)i32 j; j=i;}
                 h(i32 x):i32=sizeof x+sizeof y;"""
        self.assertEqual(self.dependencies(src,"f"),{"R","r","n"})
        self.assertEqual(self.dependencies(src,"g"),{"R","r","m","i","n","j"})
        self.assertEqual(self.dependencies(src,"h"),{"y"})

    def test_global_groups_and_enum(self):
        src = """enum{X=1,Y} rec P{i32 x,y;}
                 P a={1,2},b={.x=Y,.y=X};
                 P *p=&a,q=&b; i32 grid[X][2],count;
                 f(){q->x=grid[0][0];count++;}"""
        data = self.lookup(src,None)["symbols"]
        signatures = {r["name"]:r["signature"] for r in data}
        self.assertEqual(signatures["q"],"P* q=&b;")
        self.assertEqual(signatures["grid"],"i32 grid[X][2];")
        self.assertEqual(self.dependencies(src,"b"),{"P","X","Y"})
        self.assertIn("X",self.dependencies(src,"f"))
        self.assertEqual(self.lookup(src,"b")["targets"][0]["source"],"P b={.x=Y,.y=X};")
        self.assertIn("i32 grid[X][2],count;",query([("a.ra",src)],[],"f",False))

    def test_forward_calls_callbacks_and_types(self):
        src = """type T=i32;rec P{T value;}callback Fn(P* p);
                 Fun(Fn call){call(ptr());}
                 P item;
                 ptr():P*=&item;"""
        reply = self.lookup(src,"Fun")
        self.assertEqual([r["name"] for r in reply["dependencies"]],["T","P","Fn","ptr"])
        self.assertEqual(reply["dependencies"][-1]["signature"],"ptr():P*")
        self.assertEqual(self.dependencies(src,("Fun","ptr")),{"T","P","Fn","item"})

    def test_kernel_forms(self):
        fns = parse("dot(x,$k):u8->u64=x*k\nfill($k,!dst):u32:=k")
        src = "u32 a[5];f(){rill_fill(4,a,5);one_dot(3,4);}"
        kernels = [("lib.rk",fn) for fn in fns]
        rows = self.lookup(src,"f",kernels=kernels)["dependencies"]
        self.assertEqual([r["signature"] for r in rows],
                         ["one_dot(u8 x,u8 k):u64","rill_fill(u32 k,u32* dst,u64 count)","u32 a[5];"])
        self.assertEqual((rows[1]["file"],rows[1]["line"]),("lib.rk",2))
        self.assertIn("rill_dot(u8* x,u8 k,u64 count):u64",query([("a.ra",src)],fns,None,False))
        self.assertNotIn("one_fill",query([("a.ra",src)],fns,None,False))

    def test_data_omission_including_requested_targets(self):
        blob = "deadbeef"*30000
        nums = "90210,"*1000
        src = (f'str mesh="{blob}";i32 pixels[]={{{nums}}};'
               f'pub draw():i32{{str s="{blob}";return pixels[0]+mesh[1]+s[0];}}')
        for name in [None,"draw",("draw","mesh","pixels")]:
            for structured in [True,False]:
                out = query([("a.ra",src)],[],name,structured)
                self.assertLess(len(out),1200)
                self.assertNotIn("deadbeef",out)
                self.assertNotIn("90210",out)
                if name:
                    self.assertIn("omitted",out)
        self.assertIn("str mesh=/*",query([("a.ra",src)],[],"mesh",False))
        with self.assertRaises(Error) as caught:
            self.lookup(f'f(){{i32 "{blob}";}}',"f")
        self.assertNotIn("deadbeef",str(caught.exception))

    def test_diagnostics(self):
        for text,code in [("f(){}f(){}","E_APP"),("enum{X,X}","E_DUP"),
                          ("f(){","E_APP"),("f(){}","E_SYMBOL")]:
            with self.subTest(text=text):
                with self.assertRaises(Error) as caught:
                    self.lookup(text,"absent")
                self.assertEqual(caught.exception.code,code)
        with self.assertRaises(Error) as caught:
            self.lookup("f(){}","f",[("bad.ra","\ng(){@}")])
        self.assertEqual((caught.exception.file,caught.exception.line),("bad.ra",2))
