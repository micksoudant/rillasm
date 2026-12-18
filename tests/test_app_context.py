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

    def test_dependency_comments_only_removed_in_plain_text(self):
        sig = "host log( // logger\n    str s);"
        units = [("a.ra",sig+'f(){log("//");}')]
        for name in (None,"f"):
            plain = query(units,[],name,False)
            self.assertIn("host log(\nstr s);",plain)
            self.assertNotIn("logger",plain)
        self.assertIn('log("//")',plain)
        self.assertEqual(self.lookup(units[0][1],"f")["dependencies"][0]["signature"],sig)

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

    def test_enum_value_dependencies_and_shared_source(self):
        group = "enum{A=10,B,C=A+1,D=2}"
        src = group+"f():i32=D;"
        self.assertEqual(self.dependencies(src,"f"),{"D"})
        self.assertEqual(self.dependencies(src,"B"),{"A"})
        self.assertEqual(self.dependencies(src,("C","D")),{"A"})
        plain = query([("a.ra",src)],[],("C","D"),False)
        self.assertEqual(plain,"// a.ra:1\n"+group+"\n")
        rows = self.lookup(src,("C","D"))["targets"]
        self.assertEqual([r["source"] for r in rows],[group,group])

    def test_long_enum_carries_explicit_and_implicit_values(self):
        for size in (300,17000):
            group = "enum{First,Second,Base=Second+7,Next,Last,"+" "*size+"Other=First}"
            src = group+"i32 a[Last];"
            rows = self.lookup(src,"a")["dependencies"]
            self.assertEqual([r["signature"] for r in rows],
                             ["enum{Second=1}","enum{Base=Second+7}","enum{Last=Base+2}"])
            plain = query([("a.ra",src)],[],"Last",False)
            self.assertIn("Last",plain)
            if size>16384:
                self.assertIn("omitted",plain)
                self.assertIn("Base=Second+7",plain)
            else:
                self.assertEqual(plain,"// a.ra:1\n"+group+"\n")

    def test_long_enum_anchor(self):
        for value in (" "*17000+"1","1"+" "*17000+"+ 1"):
            src = "enum{A="+value+",B} f():i32=B;"
            row = self.lookup(src,"f")["dependencies"][0]
            self.assertTrue(row["signature"].startswith("enum{A="))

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

    def test_kernel_count_name_is_distinct(self):
        kernels = parse("f(count,$count_):u32=count+count_")
        rows = self.lookup("",None,kernels=kernels)["symbols"]
        self.assertEqual([r["signature"] for r in rows],
                         ["rill_f(u32* count,u32 count_,u64 count__):u32",
                          "one_f(u32 count,u32 count_):u32"])

    def test_division_next_to_omitted_data(self):
        text = 'i32 n;f():i32=3/"'+"5"*130+'"[0]+n;'
        expected = "f():i32=3/ /* 132 chars omitted */[0]+n;"
        self.assertEqual(self.lookup(text,"f")["targets"][0]["source"],expected)
        self.assertIn(expected,query([("a.ra",text)],[],"f",False))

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

    def test_deep_input_reports_the_offending_file(self):
        text = "\ng():i32="+"("*sys.getrecursionlimit()+"1;"
        with self.assertRaises(Error) as caught:
            self.lookup("f(){}","f",[("bad.ra",text)])
        self.assertEqual((caught.exception.code,caught.exception.file,caught.exception.line),
                         ("E_APP","bad.ra",2))
