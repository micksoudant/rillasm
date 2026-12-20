"""Language behavior, interface edits, diagnostics and the direct backend."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from core import Error, parse
import emit


class Grammar(unittest.TestCase):
    def test_grouped_and_named(self):
        for short,long in [("dot yx=x*y","dot(y,x):u32=x*y"),
                           ("clip ykx:=y>=k?k:x","clip(!o,y,$k,x):u32:=y>=k?k:x")]:
            self.assertEqual(parse(short),parse(long))
        self.assertEqual(parse("fill(!dst):u64:=0xffffffffffffffff")[0].lane.value,2**64-1)
        self.assertEqual(parse("while(class,$def):u8=class+def")[0].width,"u8")

    def test_expression(self):
        def lane(s):
            return parse("f xyk="+s)[0].lane
        self.assertEqual(lane("x+y*5<<k&y==0"),lane("(((x+(y*0x05))<<k)&y)==0b0"))
        self.assertEqual(lane("x>k?x:y>k?y:k"),lane("x>k?x:(y>k?y:k)"))
        self.assertEqual(lane("x<k?x:k").kind,"min")
        self.assertEqual(lane("k<x?x:k").kind,"max")
        self.assertEqual(lane("+".join(["x"]*201)).kind,"+")
        self.assertEqual(lane("0008").value,8)
        self.assertEqual(parse("half(a):f32=a*.5e+0")[0].lane.args[1].value,.5)

    def test_literal_limits(self):
        for t,limit in (("f32",(2**24-1)*2**104),("f64",(2**53-1)*2**971)):
            for suffix in ("",".0","e0"):
                self.assertEqual(parse(f"f(x):{t}=x*{limit}{suffix}")[0].lane.args[1].value,limit)
                with self.assertRaises(Error):
                    parse(f"f(x):{t}=x*{limit+1}{suffix}")

    def test_unsigned_folding(self):
        for w in (8,16,32,64):
            mask = (1<<w)-1
            def lane(expr):
                return parse(f"f(x):u{w}="+expr)[0].lane
            for expr,value in (("0-1",mask),(f"{mask}*{mask}",1),(f"1<<{w+3}",8),
                               ("(0-1)>>1",mask>>1),("19/3+19%3",7),("7&3|4^1",7),
                               ("1==1?2:3",2),("1!=1?2:3",3),("1<2",1),("1>2",0),
                               ("1<=2",1),("2>=2",1),("(x+7)-x",7),("(7+x)-x",7)):
                self.assertEqual(lane(expr),lane(str(value)),expr)
            self.assertEqual(lane("x<5?x:x"),lane("x"))
            for bad in ("1<2?x:x/0","x/(1+2)","1<2?x:z","1<2?x:"+str(mask+1)):
                with self.assertRaises(Error):
                    lane(bad)
        self.assertEqual(parse("f(x):f32=x+1-x")[0].lane.kind,"-")

    def test_reject(self):
        for src in ("", "def main():return 0", "a x=x\na y=y", "f kk=k", "g o=o", "a xy=x!=y==1",
                    "f k=k","a xx=x","a xy=x*0+0*z", "a xy=x?1:0","a x=x>3?x:y",
                    "a(x,$x):u8=x","a($x):u8=x","a(x):i16=x","a(x):u8=x+256",
                    "a(x):u8=x+2.5","a(x):f32=x>0","a(x):f32=x*1e40","a(x):f64=x*1e999",
                    "a(x):u8:=x", "a(!o,x):u32=o", "a(!o,x):u32:=x<2?x:o",
                    "a(!a,!b):u8:=1","main x=x","main(!d,x):u8:=x","a x=x[0]","a λ=λ",
                    "f x="+"("*120+"x"+")"*120,"f x="+"+".join(["x"]*300)):
            with self.subTest(src=src), self.assertRaises(Error):
                parse(src)

    def test_codegen(self):
        def asm(body):
            return emit.assemble(parse("f xyk:="+body),"avx2","direct",4)
        self.assertEqual(asm("x*y"),asm("y*x"))
        self.assertEqual(asm("x*(y+k)"),asm("(y+k)*x"))
        for pred in ("x<k","x>=k","x==k","x!=k"):
            self.assertEqual(asm(f"({pred})*y"),asm(pred+"?y:0"))
            self.assertNotIn("vpmulld",asm(f"y*({pred})"))
        with self.assertRaises(Error):
            emit.assemble(parse("a(x):u8=x"),"avx2","direct",4)


class Cli(unittest.TestCase):
    def call(self,*args,src="",code=0):
        p = sp.run([ROOT/"rill",*args],input=src,text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,code,p)
        self.assertFalse(p.stdout if code else p.stderr)
        return p.stderr if code else p.stdout

    def test_abi_card(self):
        guide = (ROOT/"skills/rillasm/ABI.md").read_text()
        self.assertEqual(guide, (ROOT/"bench/matched21/frozen/short").read_text())
        source = "\n".join(guide.splitlines()[:2])
        header = self.call("header", "-", src=source)
        self.assertIn("uint64_t rill_dot(", header)
        self.assertIn("void rill_cut(", header)
        self.assertNotIn("rill_rill_", header)

    def test_error_locations(self):
        def diag(data):
            return json.loads(self.call("check","-","--json",src=data,code=1))["error"]
        err = diag("dot xy=x*y\r\n\r\n  nope y=x")
        self.assertEqual((err["code"],err["line"],err["column"]),("E_INPUT",3,10))
        self.assertEqual(diag("a x=x?1:0")["code"],"E_SELECT")
        self.assertIn("E_USAGE",self.call("run","-",code=2))
        self.assertIn("E_USAGE",self.call("check","-","--unroll","7",code=2))

    def test_abi_and_protection(self):
        with tempfile.TemporaryDirectory() as d:
            old = Path(d)/"old.rk"
            old.write_text("f ykx:=x*y+k")
            alias = Path(d)/"alias"
            alias.hardlink_to(old)
            args = ["check","-","--against",old,"--json"]
            self.assertTrue(json.loads(self.call(*args,src="f(!o,y,$k,x):u32:=k"))["ok"])
            for edit in ("f xky:=x*y+k","f yk:=y","f ykx=x","f(!o,y,k,x):u32:=x",
                         "f(!o,y,$k,x):u64:=x","g xy=x"):
                self.assertIn("E_ABI",self.call(*args,src=edit,code=1))
            self.assertIn("E_PATH",self.call(*args,"-o",alias,src=old.read_text(),code=1))
            self.assertIn("E_PATH",self.call("asm",old,"-o",old,code=1))
            self.assertIn("E_MAIN",self.call("build",old,"-o",Path(d)/"app",code=1))
            self.assertEqual(old.read_text(),"f ykx:=x*y+k")

    def test_redirected_input_protection(self):
        with tempfile.TemporaryDirectory() as d:
            src,link,out = (Path(d)/n for n in ("src","link","out"))
            src.write_text(":=x\n")
            link.hardlink_to(src)
            for dest in (src,link):
                with src.open("rb") as file:
                    p = sp.run([ROOT/"rill","check","-","-o",dest],stdin=file,capture_output=True)
                self.assertEqual(p.returncode,1)
                self.assertIn(b"E_PATH",p.stderr)
                self.assertEqual(src.read_text(),":=x\n")
            out.write_text("previous")
            self.call("check","-","-o",out,src=src.read_text())
            self.assertEqual(out.read_text(),"ok\n")

    def test_standalone(self):
        with tempfile.TemporaryDirectory(prefix="clean slate ") as tmp:
            d = Path(tmp)
            shutil.copy2(ROOT/"rill",d)
            shutil.copytree(ROOT/"compiler",d/"compiler")
            (d/"t").symlink_to("rill")
            (d/"demo.rk").write_text("main(x,!out):u8:=255-x")
            self.assertEqual(sp.check_output([d/"t","run","demo.rk"],cwd=d,input=b"\x00\xff"),b"\xff\x00")
            self.assertEqual(sp.check_output([d/"rill","--version"],cwd=d),b"RillASM 2.0.0\n")

    @unittest.skipUnless(Path("/dev/full").exists(), "Linux output failure test")
    def test_output_failure(self):
        with open("/dev/full","wb") as out:
            p = sp.run([ROOT/"rill","run",ROOT/"demos/rot13.rk"],stdout=out,input=b"A",timeout=10)
            self.assertEqual(p.returncode,1)


class Guide(unittest.TestCase):
    def test_examples(self):
        guide = (ROOT/"skills/rillasm/SKILL.md").read_text()
        self.assertEqual(guide,(ROOT/"bench/author/width/examples/skill.md").read_text())
        examples = guide.split("```")[1].strip().splitlines()
        # The last two examples are separate standalone programs, each declaring main.
        library, entry, counter = examples[:-2], examples[-2], examples[-1]
        total,mapping,product = parse("\n".join(library))
        self.assertEqual(total.lane.kind,"load")
        self.assertEqual(mapping.output,"o")
        self.assertEqual([p.role for p in mapping.params],["out","in","scalar"])
        self.assertEqual((product.width,product.lane.width),("u8","u64"))
        self.assertEqual(counter+"\n",(ROOT/"demos/count.rk").read_text())
        self.assertEqual(len(parse((ROOT/"demos/kernels.rk").read_text())),3)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"guide.rk"
            for program,expected in [(entry,b"\x00\xff\xaa"),(counter,b"1\n")]:
                src.write_text(program)
                self.assertEqual(sp.check_output([ROOT/"rill","run",src],input=b"\xff\x00\x55"),
                                 expected)
