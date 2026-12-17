"""Experimental ordered declarations must preserve the stable kernel contract."""
import ast
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from agent.kernel import compile_source, Error, Expression, check_interface
from bench.compact.archive import packets
import build
from language import parse


def tree(expr):
    return ast.dump(ast.parse(expr,mode="eval").body)


class CompactKernel(unittest.TestCase):
    def test_precedence_and_select(self):
        for compact,ordinary in [
            ("x<k?y==0?9:k-x:y+2","(9 if y==0 else k-x) if x<k else y+2"),
            ("x<k?y:y==x?0:x","y if x<k else (0 if y==x else x)"),
            ("(x<y?x:y)^k","(x if x<y else y)^k"),
            ("(x>y?x:y)<k?x:y","x if (x if x>y else y)<k else y"),
            ("x^y<k?1:0","1 if (x^y)<k else 0"),
            ("x-y-k","(x-y)-k"),
            ("y<<31|x>>31^5","(y<<31)|((x>>31)^5)"),
            ("(x>=k)&(y<=k)","(x>=k)&(y<=k)")]:
            _,f = compile_source("pick xyk:="+compact)
            self.assertEqual(ast.dump(f["pick"].tree),tree(ordinary))

    def test_generated_infix_chains(self):
        rng = random.Random(3017)
        ops = "+ - * << >> ^ | & < <= > >= == !=".split()
        for _ in range(1000):
            s = "x"+"".join(rng.choice(ops)+rng.choice("xyk") for _ in range(rng.randrange(13)))
            candidate = Expression(1,s,0,"xyk")
            expected = ast.parse(s,mode="eval").body
            if isinstance(expected,ast.Compare) and len(expected.ops)>1:
                with self.assertRaises(Error):
                    candidate.read()
            else:
                self.assertEqual(tree(candidate.read()),ast.dump(expected),s)

    def test_flat_and_grouped(self):
        flat = "+".join(["x"]*201)
        source,funcs = compile_source("many x="+flat)
        self.assertIn(flat,source)
        self.assertEqual(ast.dump(funcs["many"].tree),tree(flat))
        for expr in ("x-(y-k)", "(x<k)==(y<k)", "(x<<k)>>y",
                     "x<(k<y)", "(x<y?1:0)+(y<k?2:3)"):
            got = Expression(1,expr,0,"xyk").read()
            expected = "(1 if x<y else 0)+(2 if y<k else 3)" if "?" in expr else expr
            self.assertEqual(tree(got),tree(expected))
        for name in ("if","or","None","mask"):
            with self.assertRaises(Error) as err:
                compile_source("  "+name+" x=x")
            self.assertEqual(err.exception.info["code"],"E_NAME")
            self.assertEqual(err.exception.info["column"],3)
        for value in (0,1,4294967295):
            _,funcs = compile_source("lit x="+"0"*5000+str(value))
            self.assertEqual(funcs["lit"].tree.value,value)
        with self.assertRaises(Error):
            compile_source("lit x=0004294967296")

    def test_order_and_unused_inputs(self):
        src = "\r\n  splice\tykx := (y<<31|x>>31)^5\r\nscore yxk=x\n"
        _,funcs = compile_source(src)
        ordinary = parse("def splice(o,y,k:u32,x):store(o,(y<<31|x>>31)^5)\n"
                         "def score(y,x,k:u32):return sum(x)\n")
        self.assertEqual(build.header(funcs),build.header(ordinary))
        self.assertEqual(build.c_source(funcs),build.c_source(ordinary))
        check_interface(compile_source("score yxk=0\nsplice ykx:=k")[1],funcs)
        for edit in ("score xyk=x","score yx=x","score yxk:=x","other yxk=x"):
            with self.assertRaises(Error) as err:
                check_interface(compile_source("splice ykx:=x\n"+edit)[1],funcs)
            self.assertEqual(err.exception.info["code"],"E_ABI")

    def test_reject(self):
        for src in ("","def f(a):return sum(a)","sum x=x","main x=x","f xx=x","f xo=x",
                    "f k=k","f x:=o","f x=y","f x=x+z*0","f x=4294967296",
                    "f x=x\nf y=y","f x=x<1<2","f x=x>3?x","f x=x>3?x:",
                    "f x=x>1?2:3:4","f x=x[1]","f x=x()","f x=x;y","f x=x#abc",
                    "f x=x\u2028g y=y","f x=x\x00","f x=x\\\ng y=y","f x=x+K","f x=x if x>0 else 0"):
            with self.subTest(src=src),self.assertRaises(Error):
                compile_source(src)

    def test_guard_diagnostic(self):
        for expr in ("x?9:0","(x<k)&(y==0)?9:0","(x<k?0:y)?1:2"):
            line = "  level yxk:="+expr
            with self.assertRaises(Error) as err:
                compile_source("dot ab=a*b\n\n"+line)
            detail = err.exception.info
            self.assertEqual((detail["line"],detail["column"]),(3,line.rindex("?")+1))
            self.assertEqual(detail["code"],"E_SELECT")
            self.assertIn("one unsigned comparison",detail["hint"])

    def test_ternary_archive(self):
        rows = list(packets())
        self.assertEqual(len(rows),18)
        for slot,raw,score in rows:
            _,funcs = compile_source(raw)
            self.assertEqual(len(funcs),7)
            self.assertEqual(hashlib.sha256(build.header(funcs).encode()).hexdigest(),score["header"],slot)
            # Direct emission needs no host AVX2 execution. Cross-GCC hashes are audited separately.
            if build.HOST=="x86_64":
                asm = build.assemble(funcs,"direct","avx2",4)[0]
                self.assertEqual(hashlib.sha256(asm.encode()).hexdigest(),score["routes"]["direct"]["asm"],slot)

    def test_explicit_types_and_signature_positions(self):
        for width in ("u8","u16","u32","u64","f32","f64"):
            for fields in itertools.permutations(["!result","data","$gain","$bias"]):
                src = f"scale({','.join(fields)}):{width}:=data*gain+bias"
                args = {"!result":f"result:Out[{width}]","data":f"data:In[{width}]",
                        "$gain":f"gain:{width}","$bias":f"bias:{width}"}
                params = ",".join(args[f] for f in fields)
                expected = parse(f"@kernel\ndef scale({params}):store(result,data*gain+bias)")
                expanded,actual = compile_source(src)
                self.assertEqual(build.header(actual),build.header(expected),src)
                self.assertEqual(build.c_source(parse(expanded)),build.c_source(expected),src)
        _,a = compile_source("scale xky:=x*k+y")
        _,b = compile_source("scale(!o,x,$k,y):u32:=x*k+y")
        check_interface(a,b)
        self.assertEqual(build.header(a),build.header(b))
        for changed in ("scale(!o,x,k,y):u32:=x*k+y","scale(x,!o,$k,y):u32:=x*k+y",
                        "scale(!o,x,$k,y):u64:=x*k+y","scale(!o,x,$k,$y):u32:=x*k+y"):
            with self.assertRaises(Error) as err:
                check_interface(compile_source(changed)[1],b)
            self.assertEqual(err.exception.info["code"],"E_ABI")

    def test_typed_reductions_and_literals(self):
        raw = ("below(letters,$bound):u8=letters<bound?0b1:0\n"
               "fill(!output):u64:=0xffffffffffffffff\n"
               "coef(samples):f64=samples*.25+2e-2\n"
               "paint32(!dst,$value):u32:=value\n"
               "small x=x&0xFF")
        expanded,prog = compile_source(raw)
        self.assertEqual(prog["below"].ret,"u8")
        self.assertEqual(prog["fill"].tree.value,2**64-1)
        self.assertEqual(prog["coef"].ret,"f64")
        self.assertEqual(prog["paint32"].output,"dst")
        self.assertEqual(build.header(prog),build.header(parse(expanded)))
        self.assertEqual(ast.dump(prog["small"].tree),tree("x&255"))

    def test_invalid_named_forms(self):
        for text in ("f(src):u8:=src","f(!dst,src):u32=src","f(!a,!b):u32:=0",
                     "f($factor):u16=factor","f(!dst,src):u32:=dst","f(!x,x):u32:=x",
                     "f(x,$x):u32=x","f(,x):u8=x","f(x,):u8=x","f():u32=1",
                     "f(x):i32=x","f(x):u32=x+1.5","f(x):u8=x+256","f(x):u8=0x100",
                     "f(x):u64=18446744073709551616","f(x):f32=x>0?x:0",
                     "f(x):f32=x^1","f(x):f32=x+1e40","f(x):f64=1e999",
                     "f(x,$y):u32=x+$y","f(x):u32=unknown","f(while):u32=1",
                     "f(x):u32=0x","f(x):u16=0b102","f($x,y)=x+y"):
            with self.subTest(text=text), self.assertRaises(Error):
                compile_source(text)

    def test_mixed_source_positions(self):
        prefix = "initialval(src):u8=src\n\nnextval x=x\n"
        with self.assertRaises(Error) as err:
            compile_source(prefix+"  third(src):f32=1e40")
        self.assertEqual((err.exception.info["line"],err.exception.info["column"]),(4,18))
        with self.assertRaises(Error) as err:
            compile_source(prefix+"fourth(src):u16=src?1:0")
        self.assertEqual((err.exception.info["line"],err.exception.info["code"]),(4,"E_SELECT"))
        _,old = compile_source(prefix+"last(data,$s):u16=data*s")
        _,new = compile_source(prefix+"last(data,$s):u8=data*s")
        with self.assertRaises(Error) as err:
            check_interface(new,old)
        self.assertEqual(err.exception.info["line"],4)

    def test_cli(self):
        def run(*args,src="dot ab=a*b",code=0):
            p = sp.run([ROOT/"rill-k",*args],input=src,text=True,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,code,p.stderr)
            return p.stdout if code==0 else p.stderr
        self.assertIn("rill_dot",json.loads(run("check","-","--json"))["abi"]["dot"])
        self.assertIn("def dot(a,b)",run("expand","-"))
        self.assertIn("rill_dot",run("c","-"))
        self.assertIn("rill_dot",run("asm","-","--target","portable"))
        self.assertEqual(json.loads(run("check","-","--unroll","3","--json",code=2))["error"]["code"],"E_USAGE")
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)/"base.rk"
            base.write_text("dot ab=a*b")
            out = Path(d)/"result.h"
            run("header","-","--against",base,"-o",out,src="dot ab=a")
            saved = out.read_bytes()
            self.assertIn("E_ABI",run("header","-","--against",base,"-o",out,src="dot ba=a",code=1))
            self.assertEqual(saved,out.read_bytes())
            alias = Path(d)/"alias"
            alias.hardlink_to(base)
            self.assertIn("E_PATH",run("expand",base,"-o",alias,code=1))
            self.assertIn("E_PATH",run("expand","-","--against",base,"-o",alias,code=1))
            self.assertEqual(base.read_text(),"dot ab=a*b")
