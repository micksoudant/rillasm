"""Application source diagnostics must precede target-specific C compilation."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"


class AppDiagnostics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def app(self,*sources,options=(),error=None):
        files = []
        for i,source in enumerate(sources):
            files.append(f"unit{i}.ra")
            (self.d/files[-1]).write_text(source)
        result = sp.run([RILL,"app",*files,*options,"--json"],cwd=self.d,
                        capture_output=True,text=True,timeout=10)
        if error is None:
            self.assertEqual(result.returncode,0,result)
            return result.stdout
        self.assertEqual(result.returncode,1,result)
        self.assertFalse(result.stdout)
        diag = json.loads(result.stderr)["error"]
        unit,line,col = error
        self.assertEqual((diag["code"],diag["file"],diag["line"],diag["column"]),
                         ("E_APP",files[unit],line,col),diag)
        return diag

    def test_literal_before_target_selection(self):
        source = "i32 slots[6];\r\npub last():i32=slots[6];"
        out = self.d/"last.o"
        out.write_bytes(b"saved")
        for target in ("x86-64","wasm32","aarch64"):
            for mode in ((),("--emit","obj","-o",out)):
                with self.subTest(target=target,mode=mode):
                    diag = self.app(source,options=("--target",target,*mode),error=(0,2,22))
                    self.assertIn("slots",diag["message"])
                    self.assertIn("0 to 5",diag["hint"])
                    self.assertEqual(out.read_bytes(),b"saved")

    def test_direct_reads_writes_and_addresses(self):
        for expr,token in (("a[-1]=0","-1"),("a[0xau]++","0xa"),("a[(+010)]","(+"),
                           ("(a)[0b1010]","0b"),("&a[11]","11"),("&(a[10]+1)","10"),
                           ("&p[10].x","10"),("grid[0][3]","3"),("&grid[2][0]","2")):
            with self.subTest(expr=expr):
                self.app("rec P{i32 x;} P p[10]; i32 a[10],grid[2][3];",
                         "bad(){\n"+expr+";}",error=(1,2,expr.index(token)+1))

    def test_known_local_lengths_and_scope_exit(self):
        for declaration in ("keep i32 a[2];","i32 x,a[2],y;",
                            "i32 a[2];{i32 a[8];a[2]=0;}",
                            "i32 a[2];if(1)i32 a[3];",
                            "i32 a[2];for(i32 a=0;a<1;a++){}",
                            "i32 a[2];for a:1{}"):
            with self.subTest(declaration=declaration):
                self.app("i32 a[8]; f(){"+declaration+"\na[2]=1;}",error=(0,2,3))

    def test_in_range_shadowing_and_indirect_access(self):
        self.app("""
            rec Field{i32 a[6];}
            i32 a[2],b[2][3];
            read(i32* a):i32=a[5];
            addr():i32*=&a[2];
            wrapped():i32* = &((a[2]));
            row():i32* = &b[1][3];
            pub f(i32 n,Field* p):i32{
                {i32 a[6];a[5]=0;}
                {i32* a=p->a;a[5]=0;}
                for(i32 a[6];n>0;n--){a[5]=0;}
                for a=a[1]:2{p->a[a]=a;}
                return sizeof a+a[n]+a[2-1]+a[-0xffffffff]+p->a[5]+b[1][2];
            }
        """)

    def test_global_order(self):
        diag = self.app("reset(){crew[0]=1;}\ni32 crew[4];",error=(0,1,9))
        self.assertIn("unit0.ra:2:5",diag["hint"])
        diag = self.app("reset():u32=sizeof crew;","\ni32 crew[4];",error=(0,1,20))
        self.assertIn("unit1.ra:2:5",diag["hint"])
        self.app("""
            rec P{i32 crew;}
            first(P* p):i32=second(p->crew);
            other(i32 crew):i32=crew;
            f(){for crew:3{other(crew);}for(i32 crew=0;crew<2;crew++)other(crew);}
        ""","i32 crew[4]; second(i32 n):i32=crew[n];")

    def test_duplicate_declaration(self):
        for first,second in (("i32 x;","i32 x;"),("host x():i32;","pub x():i32=7;"),
                            ("host x():i32;","host x():i32;"),("x(){}","x(){}"),
                            ("i32 x;","x(){}"),("x(){}","i32 x;")):
            with self.subTest(first=first,second=second):
                diag = self.app(first,"\n"+second,error=(1,2,second.index("x")+1))
                self.assertIn("Duplicate",diag["message"])
                self.assertIn(f"unit0.ra:1:{first.index('x')+1}",diag["hint"])
        self.app("i32 x,x;",error=(0,1,7))

    def test_pointer_return_only(self):
        source = "i32 a[2];i32* p; pub data():i32*=&a[0]; ptr():i32**=&p; f(){a[0]*=2;}"
        c = self.app(source,options=("--emit","c"))
        self.assertIn("(a[0] *= 2)",c)
        self.assertEqual(c,self.app(source.replace("*=&","* = &"),options=("--emit","c")))
        self.app("i32*=ptr;",error=(0,1,4))

    def test_sizeof_type(self):
        for operand in ("Pt","(Pt)","i32"):
            diag = self.app("rec Pt{i32 x;}\nf():u32=sizeof "+operand+";",error=(0,2,16))
            self.assertIn("variable name",diag["message"])
            self.assertIn("sizeof name",diag["hint"])

    def test_loop_initializer_counts_declarators(self):
        self.app("""pub main():i32{
            for(char c=';';c<60;c++){}
            for(str s=";";s[0];s++){}
            return 0;
        }""")
        diag = self.app("f(){for(i32 i=0,j=1;i<j;i++){} }",error=(0,1,17))
        self.assertIn("one variable",diag["message"])

    def test_grouped_dimensions(self):
        for expr in ("(grid[0])[3]","((grid)[n])[3]","(((grid))[1])[3]"):
            self.app("i32 grid[2][3];f(i32 n){\n"+expr+";}",error=(0,2,expr.index("3")+1))
        self.app("i32 grid[2][3];f(){i32* p=&(grid[1])[3];(grid[1]+1)[1]=0;}")

    def test_sizeof_requires_variable(self):
        for src in ("enum{X=2}", "X(){}", "host X();", ""):
            self.app(src+"\nf():u32=sizeof X;",error=(0,2,16))
        self.app("f():u32=sizeof X;type X=i32;",error=(0,1,16))
        self.app("f(i32 x):i32{return sizeof x;} pub g():i32{i32 f;return sizeof f;}")

    def test_deep_second_file(self):
        src = "\ng():i32="+"("*2000+"1"+")"*2000+";"
        Path(self.d/"valid.ra").write_text("f(){}")
        Path(self.d/"deep.ra").write_text(src)
        for args in ([],["symbols"],["context","g"]):
            p = sp.run([RILL,"app",*args,"valid.ra","deep.ra","--json"],cwd=self.d,
                       capture_output=True,text=True,timeout=10)
            error = json.loads(p.stderr)["error"]
            self.assertEqual((error["code"],error["file"],error["line"]),("E_APP","deep.ra",2))
            self.assertIn("nesting",error["message"])

    def test_large_diagnostics(self):
        tasks = []
        for source,code in (('pub main():i32=0;\n"'+'ab'*50000+'"',"E_APP"),
                            ('pub main():i32{'+''.join(f'z{n}=1;' for n in range(500))+'}',"E_APP"),
                            ('f(i32 x){}\npub main():i32{'+'f();'*500+'return 0;}',"E_CC")):
            path = self.d/f"case{len(tasks)}.ra"
            path.write_text(source)
            task = ["app",path.name]
            for flags in ([],["--json"]):
                p = sp.run([RILL,*task,*flags],cwd=self.d,text=True,capture_output=True,timeout=10)
                self.assertEqual(p.returncode,1)
                self.assertLess(len(p.stderr),1100)
                self.assertIn(code,p.stderr)
                if flags:
                    err = json.loads(p.stderr)["error"]
                    self.assertEqual(err["file"],path.name)
                    self.assertEqual(err["line"],1 if "z0" in source else 2)
            tasks.append(json.dumps(task))
        batch = sp.run([RILL,"batch"],cwd=self.d,input="\n".join(tasks)+"\n",
                       text=True,capture_output=True,timeout=10)
        self.assertEqual(batch.returncode,1)
        self.assertEqual(len(batch.stdout.splitlines()),3)
        for line in batch.stdout.splitlines():
            self.assertLess(len(line),1100)
            self.assertFalse(json.loads(line)["ok"])
