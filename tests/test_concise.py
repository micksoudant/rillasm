"""Opt-in compact replies must preserve call order, failures and ordinary CLI behavior."""
import json
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RILL=ROOT/"rill"


class CompactReplies(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        shutil.copytree(ROOT/"examples/projects/rollup",self.d,dirs_exist_ok=True)

    def cli(self,*args,src="",status=0):
        p=sp.run([RILL,*args],input=src,text=True,cwd=self.d,capture_output=True,timeout=30)
        self.assertEqual(p.returncode,status,p)
        self.assertEqual(p.stdout if status else p.stderr,"")
        return p.stderr if status else p.stdout

    def test_success_and_usage(self):
        self.assertEqual(self.cli("check","-q"),"ok\n")
        self.assertEqual(self.cli("test",".","-q"),"ok 3\n")
        self.assertEqual(self.cli("build",".","-q","-o","bin"),"ok\n")
        self.assertEqual(sp.check_output([self.d/"bin"],input=b"a\nb\n"),b"2\n")
        error=json.loads(self.cli("check","missing","--json","-q",status=2))
        self.assertEqual(error["error"]["code"],"E_USAGE")
        for cmd in ("fmt","asm","tune","ref","run"):
            self.assertIn("E_USAGE",self.cli(cmd,"-q",status=2))
        self.assertEqual(self.cli("run","-","--args","-q",src="def main():say(arg(1));return 0"),"-q")

    def test_signature_on_error(self):
        (self.d/"lines.rill").write_text("@export\ndef add(z:u8,a,b:i32)->u64:return a")
        short=self.cli("check",".","-q",status=1)
        full=json.loads(self.cli("check",".","--json",status=1))["error"]
        self.assertEqual(full["message"],"Expected 3 positional arguments for add.")
        self.assertEqual(full["hint"],"")
        self.assertNotIn("callee",full)
        signature="lines.add(z:u8,a:u64,b:i32)->u64"
        self.assertEqual(short,f'main.rill:{full["line"]}:{full["column"]}-{full["end_column"]} E_ARITY positional {signature}\n')
        self.assertEqual(self.cli("symbols","-q","--name","add"),"lines.rill:2 export "+signature+"\n")
        self.assertEqual(self.cli("symbols","-","-q",src="def dot(a,b):return sum(a*b)"),
                         "-:1 kernel dot(a:In[u32],b:In[u32])->u32\n")

    def test_spans_and_locations(self):
        (self.d/"items.rill").write_text("@export\n@record\nclass Item:\n z:u8\n a:u64\n"
                                         "@export\ndef setitem(b:Span[Item]):b[0].a=0\n")
        path=self.d/"a:b.rill"
        path.write_text('from items import Item,setitem\ndef main():\n say("é");setitem(\n )\n return 0')
        expected="items.setitem(b:Span[items.Item])->void"
        error=self.cli("check",str(path),"-q",status=1)
        self.assertIn("'a:b.rill':3:11-4:3 E_ARITY positional "+expected,error)
        symbols=self.cli("symbols",str(path),"-q")
        self.assertIn("items.Item{z:u8@0,a:u64@8}/16",symbols)
        self.assertIn(expected,symbols)

    def test_reference(self):
        (self.d/"rill.json").write_text("bad manifest")
        self.assertIn("types",self.cli("ref"))
        self.assertIn("def main()",self.cli("ref","io,types"))
        names=(ROOT/"skills/rillasm/references/signatures.txt").read_text().split("\n\n")[1]
        queries=",".join(row.split("(")[0] for row in names.splitlines())
        self.assertEqual(self.cli("ref",queries).splitlines()[:-1],names.splitlines())
        self.assertIn("item = text, integer or buf",self.cli("ref","types, emit"))
        self.assertIn("decimals f64",self.cli("ref","types"))
        self.assertIn("records(u64)",self.cli("ref","records"))
        self.assertEqual(self.cli("ref","chunks,records"),self.cli("ref","chunks"))
        self.assertEqual(self.cli("ref","sum,store,kernel"),self.cli("ref","kernel"))
        self.assertIn("allocates n zeroed records",self.cli("ref","repair"))
        self.assertEqual(self.cli("ref","min,max"),self.cli("ref","max"))
        self.assertIn("x if x<y else y",self.cli("ref","start,min"))
        self.assertIn("E_SYMBOL",self.cli("ref","write,unknown",status=1))
        self.assertIn("E_USAGE",self.cli("ref","types","-o","rill.json",status=2))
        self.assertEqual((self.d/"rill.json").read_text(),"bad manifest")

    def test_test_failure(self):
        p=self.d/"main.rill"
        p.write_text(p.read_text().replace("n=0","n=1"))
        error=self.cli("test","-q",status=1)
        self.assertIn("E_TEST",error)
        self.assertIn("Expected exit",error)

    def test_short_profile(self):
        start=self.cli("ref","start")
        self.assertEqual(start,(ROOT/"bench/transfer/card.md").read_text())
        self.assertIn('emit(n,"\\n")',self.cli("ref","speed"))
        src=start.split("```rill\n")[1].split("```")[0]
        self.assertEqual(self.cli("check","-","-q",src=src),"ok\n")

    def test_inline(self):
        src="""@record
class Item:
 x:u8
 y:u16
def step(x)->u64:
 if x==0:
  return 3
 elif x==1:
  return x
 else:
  return x+1
def main():
 a=Item()
 a.x=1
 a.y=2
 say("a:;é")
 n=0
 for i in range(3):
  n+=step(i)
  if i==0:continue
  n+=1
 print(n)
 return 0
"""
        normal=self.cli("compact","-",src=src)
        short=self.cli("compact","-","-q",src=src)
        self.assertLess(len(short),len(normal))
        self.assertIn("if x==0:return 3",short)
        self.assertIn("a.x=1;a.y=2",short)
        self.assertEqual(self.cli("compact","-","-q",src=short),short)
        self.assertEqual(self.cli("asm","-",src=src),self.cli("asm","-",src=short))
        self.assertEqual(self.cli("run","-",src=short),"a:;é9\n")
        self.assertIn("E_FORM",self.cli("compact",".","-q",status=1))
