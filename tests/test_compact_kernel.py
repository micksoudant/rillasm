"""Experimental ordered declarations must preserve the stable kernel contract."""
import ast
import hashlib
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
