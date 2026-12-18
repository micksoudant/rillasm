"""Large source literals, source maps and omitted context."""
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"compiler"))
from app import Parser, TOKEN, TYPES, translate
from app_context import query
from core import Error


class Literals(unittest.TestCase):
    def test_string_boundaries(self):
        old = re.compile(r'"(?:[^"\\\r\n]|\\[^\n\r])*"')
        import itertools
        for chars in itertools.product('a"\\\r\n',repeat=5):
            token = '"'+''.join(chars)+'"tail'
            ref = old.match(token)
            got = TOKEN.match(token)
            self.assertEqual(got and got[0],ref and ref[0])
        body = 'a'*500000+r'\"\\'+('b'*500000)
        expr = 'str x="'+body+'";'
        parser = Parser("a.ra",expr,TYPES)
        self.assertEqual(parser.tokens[3],('"'+body+'"',1,7))
        self.assertEqual(parser.tokens[4],(';',1,len(expr)))
        for bad in (expr[:-2],expr.replace("b","\0",1)):
            with self.assertRaises(Error):
                Parser("a.ra",bad,TYPES)

    def test_trigraph_source_position(self):
        for suffix in "=/'()!<>-":
            units = [("a.ra","f(){}"),("b.ra",'\nstr s="ab??'+suffix+'";')]
            for job in (lambda:translate(units,[]),lambda:query(units,[],None,False)):
                with self.assertRaises(Error) as caught:
                    job()
                e = caught.exception
                self.assertEqual((e.code,e.file,e.line,e.column),("E_APP","b.ra",2,10))
        translate([("ok.ra",'// ??/\nstr s="?\\?/";f(){}')],[])

    def test_omitted_bodies(self):
        src = ''.join('pub '+k+'():i32{'+' '*17000+'return 1;}' for k in ('abc','xyz'))
        text = query([("a.ra",src)],[],("abc","xyz"),False)
        self.assertIn("pub abc():i32 /*",text)
        self.assertIn("pub xyz():i32 /*",text)
        self.assertLess(len(text),150)

    def test_omitted_globals(self):
        src = 'i32 a='+' '*17000+'1;rec Vessel{i32'+' '*17000+'x;}f(){}'
        for key in ("a","Vessel"):
            text = query([("a.ra",src)],[],key,False)
            self.assertIn(key+" /*",text)
            self.assertLess(len(text),90)
        self.assertIn("i32 a;",query([("a.ra",src)],[],None,False))

    def test_line_paths(self):
        targets = ["portable"]
        if shutil.which("clang") and b"wasm32" in sp.check_output(["clang","--print-targets"]):
            targets.append("wasm32")
        with tempfile.TemporaryDirectory() as d:
            for name in ('🏴.ra','cloud??-.ra','é"\\x.ra','a\x01b.ra'):
                for target in targets:
                    with self.subTest(path=name,target=target):
                        args = [ROOT/"rill","app",name,"--json","--target",target]
                        (Path(d)/name).write_text("pub f():i32=9;")
                        sp.run(args,cwd=d,check=True,capture_output=True,timeout=12)
                        (Path(d)/name).write_text('pub f():i32{str x="s";\n return x;}')
                        p = sp.run(args,cwd=d,capture_output=True,timeout=12)
                        e = json.loads(p.stderr)["error"]
                        self.assertEqual((e["file"],e["line"],e["code"]),(name,2,"E_CC"))
