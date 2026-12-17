"""The same binding must drive ABI, bounds, permissions and lifetime."""
from pathlib import Path
import subprocess as sp
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/rillasm/scripts"))
from language import Error,parse


class Storage(unittest.TestCase):
    def test_scopes_and_roots(self):
        src="""@record
class Pair:
 flag:u8
 v:u64
def f(src:buf,cond):
 data=buffer(8)
 view=slice(data,1,7)
 either=view if cond else slice(src,0,1)
 rows=Pair(3)
 a=span(rows,0,2)
 b=span(a,1,1)
 for z in chunks(3):
  part=slice(z,0,1)
  if cond:
   x=buffer(2)
   continue
  else:
   x=buffer(1)
   break
"""
        fn=parse(src)["f"]
        bindings=list(fn.bindings.values())
        p={x.name:x for x in bindings}
        self.assertEqual(p["either"].roots,p["data"].roots | fn.params["src"].roots)
        self.assertEqual(p["part"].roots,p["z"].roots)
        self.assertEqual(p["z"].origin,"iteration")
        self.assertNotEqual(p["z"].scope,p["data"].scope)
        self.assertEqual(p["b"].roots,p["rows"].roots)
        self.assertEqual((p["b"].origin,p["b"].stride,p["b"].layout.offsets["v"]),("view",16,8))
        self.assertEqual(len({x.roots for x in bindings if x.name=="x"}),2)
        with self.assertRaisesRegex(Error,"Unknown variable"):
            parse(src+" write(part)\n")

    def test_permissions(self):
        head="""def put2(x:Out[u16],y:Out[u16],z:In[u16]):
 x[0]=z[0]
 y[0]=z[0]
def f(i:In[u16],o:Out[u16]):
 a:Buf[u16]=zeros(2)
 b:Buf[u16]=zeros(2)
 c:Buf[u16]=zeros(3)
"""
        parse(head+" d:Buf[u16]=zeros(2)\n put2(a,b,d)")
        for args,code in [("a,a,b","E_ALIAS"),("a,b,a","E_ALIAS"),("o,o,i","E_ALIAS"),
                          ("a,b,c","E_LENGTH"),("a,b,i","E_LENGTH"),("i,o,i","E_BUFFER"),
                          ("a,b,o","E_BUFFER")]:
            with self.subTest(args=args), self.assertRaises(Error) as err:
                parse(head+f" put2({args})")
            self.assertEqual(err.exception.info["code"],code)

    def test_implicit_count(self):
        f=parse("def f(x,a,k:u32):return sum(x^x)")["f"]
        self.assertEqual(f.lane.kind,"const")
        self.assertEqual(f.params["x"].roots,f.params["a"].roots)
        self.assertEqual(f.params["a"].stride,4)
        self.assertEqual(f.proto(),"uint32_t rill_f(const uint32_t *restrict v_x, const uint32_t *restrict v_a, uint32_t v_k, uint64_t count)")

    def test_alias_updates(self):
        src="""@record
class Row:
 v:u64
def bump(x:Span[Row],y:Span[Row])->u64:
 y[0].v+=7
 return x[1].v
def main():
 rows=Row(3)
 a=span(rows,0,3)
 b=span(a,1,1)
 a[1].v=3
 b[0].v+=bump(a,b)
 print(rows[1].v)
 raw=buffer(4)
 other=buffer(1)
 raw[1]=7
 s=slice(raw,1,3) if len(b) else other
 t=slice(s,0,2)
 t[0]+=raw[1]
 print(s[0])
 return 0
"""
        self.assertEqual(sp.check_output([ROOT/"rill","run","-"],input=src.encode()),b"13\n14\n")
