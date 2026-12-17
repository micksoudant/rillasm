"""Black-box expression edits, handoff signatures and failure isolation."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"
BASE = (b"\r\n\tcost(y,x):u8->u64 = x==y\r\n"
        b" \t\npick(!dst,a,$k,unused):u16:=a  \r"
        b"score yx=x*y\n\t:=x==0?1:0")
PATCH = b"score y-x\r\n\nmain\tx==128\rpick k\r\ncost x*y\n"
UPDATED = (b"\r\n\tcost(y,x):u8->u64 =x*y\r\n"
           b" \t\npick(!dst,a,$k,unused):u16:=k\r"
           b"score yx=y-x\n\t:=x==128")
SIG = b"cost(y,x):u8->u64 =\npick(!dst,a,$k,unused):u16:=\nscore yx=\n:=\n"


class Edits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        (self.d/"base").write_bytes(BASE)
        (self.d/"patch").write_bytes(PATCH)

    def cli(self, *args, data=b"", status=0):
        p = sp.run([RILL,*args], cwd=self.d, input=data, capture_output=True, timeout=15)
        self.assertEqual(p.returncode,status,p)
        self.assertFalse(p.stdout if status else p.stderr,p)
        return p.stderr if status else p.stdout

    def test_signatures_and_reordered_patch(self):
        self.assertEqual(self.cli("sig","-",data=BASE),SIG)
        self.assertEqual(self.cli("sig","base"),SIG)
        self.assertEqual(self.cli("edit","base",data=PATCH),UPDATED)
        self.assertEqual(self.cli("edit","base","patch","-o","new"),b"")
        self.assertEqual((self.d/"new").read_bytes(),UPDATED)
        self.assertEqual((self.d/"base").read_bytes(),BASE)
        self.assertEqual((self.d/"patch").read_bytes(),PATCH)
        self.assertEqual(self.cli("sig","new","--against","base"),SIG)
        self.assertEqual(self.cli("header","base"),self.cli("header","new"))
        self.assertEqual(self.cli("edit","new","patch"),UPDATED)

    def test_only_and_streams(self):
        changed = self.cli("edit","base","--only","pick",data=b"\ta==k?a:0\n")
        self.assertEqual(changed,BASE.replace(b":=a  ",b":=\ta==k?a:0"))
        for src,body,expected in [(b"u64=x==0\n",b"x>=128",b"32896\n"),
                                  (b":=x\n",b"x<128",bytes([1]*128+[0]*128)*257),
                                  (b"main(src):u8->u64=src\n",b"src==128",b"257\n")]:
            (self.d/"stream").write_bytes(src)
            self.assertEqual(self.cli("sig","stream"),src.partition(b"=")[0]+b"=\n")
            named = self.cli("edit","stream",data=b"main "+body)
            self.cli("edit","stream","-","--only","main","-o","new",data=body)
            self.assertEqual((self.d/"new").read_bytes(),named)
            self.assertEqual(self.cli("run","new",data=bytes(range(256))*257),expected)

    def test_bad_edits_preserve_previous_result(self):
        out = self.d/"new"
        out.write_bytes(b"accepted\n")
        for patch,code in [(b"","E_EDIT"),(b"\t \r\n","E_EDIT"),(b"pick","E_EDIT"),
                           (b"Pick a","E_EDIT"),(b"pick k\npick a","E_EDIT"),
                           (b"pick k\rscore x\rpick a","E_EDIT"),(b"score x\x0by","E_INPUT"),
                           (b"cost x\0y","E_INPUT"),(b"pick dst","E_INPUT"),
                           (b"score y\nmain 256","E_EXPR"),(b"score x\npick k/0","E_DIVISOR"),
                           (b"score y\ncost x+y\nextra x=x","E_EDIT")]:
            with self.subTest(patch=patch):
                err = self.cli("edit","base","-o","new","--json",data=patch,status=1)
                self.assertEqual(json.loads(err)["error"]["code"],code)
                self.assertEqual(out.read_bytes(),b"accepted\n")
        for target,body in [("pick",b"a\nk"),("missing",b"1"),("score",b"x\rmain x")]:
            self.assertIn(b"E_EDIT",self.cli("edit","base","--only",target,
                                            "-o","new",data=body,status=1))
        (self.d/"stale").write_bytes(BASE.replace(b"cost(y,x)",b"cost(x,y)"))
        self.assertIn(b"E_ABI",self.cli("edit","base","patch","--against","stale",
                                       "-o","new",status=1))
        self.assertEqual(out.read_bytes(),b"accepted\n")
        self.assertEqual((self.d/"base").read_bytes(),BASE)
        self.assertIn(b"E_USAGE",self.cli("check","base","--only","pick",status=2))
        self.assertIn(b"E_EDIT",self.cli("sig","base","--only","no",status=1))
        self.assertEqual(self.cli("sig","base","--only","pick"),SIG.splitlines(True)[1])
        self.assertEqual(self.cli("sig","base","--only","main"),SIG.splitlines(True)[3])
        self.assertIn(b"E_USAGE",self.cli("edit","-",status=2))

    def test_patch_locations(self):
        # The target lives on line four and has a long prefix in the original file.
        bad = b"main x\r\n\r\n  pick\t a+missing\n"
        (self.d/"bad").write_bytes(bad)
        err = json.loads(self.cli("edit","base","bad","--json",status=1))["error"]
        self.assertEqual((err["file"],err["line"],err["column"],err["code"]),
                         ("bad",3,11,"E_INPUT"))
        err = json.loads(self.cli("edit","base","--only","pick","--json",
                                  data=b"\n k/0",status=1))["error"]
        self.assertEqual((err["file"],err["line"],err["column"],err["code"]),
                         ("-",2,4,"E_DIVISOR"))
        (self.d/"broken").write_bytes(b"\nscore xy=x+z")
        err = json.loads(self.cli("edit","broken","patch","--json",status=1))["error"]
        self.assertEqual((err["file"],err["line"],err["code"]),("broken",2,"E_INPUT"))

    def test_input_aliases(self):
        (self.d/"reference").write_bytes(BASE)
        for name in ("base","patch","reference"):
            path = self.d/name
            hard,soft = self.d/(name+".hard"),self.d/(name+".soft")
            hard.hardlink_to(path)
            soft.symlink_to(path)
            for dest in (path,hard,soft):
                err = self.cli("edit","base","patch","--against","reference","-o",dest,status=1)
                self.assertIn(b"E_PATH",err)
                self.assertTrue(path.samefile(dest))
        with (self.d/"patch").open("rb") as patch:
            p = sp.run([RILL,"edit","base","-o","patch.hard"],cwd=self.d,
                       stdin=patch,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,1)
        self.assertIn(b"E_PATH",p.stderr)
        self.assertIn(b"E_PATH",self.cli("sig","base","-o","base.hard",status=1))
        self.assertEqual((self.d/"base").read_bytes(),BASE)
        self.assertEqual((self.d/"reference").read_bytes(),BASE)
        self.assertEqual((self.d/"patch").read_bytes(),PATCH)

    def test_stage_beside_resolved_output(self):
        (self.d/"a"/"b").mkdir(parents=True)
        actual = self.d/"a"/"actual"
        actual.mkdir()
        (self.d/"jump").symlink_to("a/b")
        dest = "jump/../actual/new"
        self.cli("edit","base","patch","-o",dest)
        self.assertEqual((actual/"new").read_bytes(),UPDATED)
        self.assertEqual(list(actual.iterdir()),[actual/"new"])

    def test_batch_isolation(self):
        (self.d/"bad").write_bytes(b"cost x\npick missing")
        jobs = [["edit","base","patch","-o","new"],["edit","base","bad","-o","new"],
                ["edit","base","-o","new"],["edit","base","-","-o","new"],
                ["edit","base","patch"],["sig","new"],["sig","new","-o","summary"],
                ["check","new","--against","base"]]
        data = "".join(json.dumps(job)+"\n" for job in jobs).encode()
        p = sp.run([RILL,"batch"],cwd=self.d,input=data,capture_output=True,timeout=15)
        self.assertEqual((p.returncode,p.stderr),(1,b""))
        rows = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([row.get("error",{}).get("code") for row in rows],
                         [None,"E_INPUT","E_USAGE","E_USAGE","E_USAGE","E_USAGE",None,None])
        self.assertEqual((self.d/"new").read_bytes(),UPDATED)
        self.assertEqual((self.d/"summary").read_bytes(),SIG)

    def test_native_abi_and_output(self):
        self.cli("edit","base","patch","-o","new")
        self.cli("header","base","-o","old.h")
        self.cli("asm","new","-o","new.s")
        self.assertEqual((self.d/"new.s").read_bytes(),self.cli("asm","-",data=UPDATED))
        (self.d/"caller.c").write_text(r"""
#include "old.h"
#include <assert.h>
int main(void) {
    uint8_t x[257], y[257], dst[257];
    uint16_t a[257], b[257], z[257];
    uint32_t p[257], q[257];
    uint64_t cost = 0;
    uint32_t score = 0;
    for (unsigned i=0; i<257; ++i) {
        x[i]=i; y[i]=255-i;
        p[i]=i*2654435761u; q[i]=i*7;
        a[i]=i+1; b[i]=i+2;
    }
    for (unsigned n=0; n<=257; ++n) {
        if (n) {
            unsigned i=n-1;
            cost+=(uint64_t)x[i]*y[i];
            score+=p[i]-q[i];
        }
        assert(rill_cost(y,x,n)==cost);
        assert(rill_score(p,q,n)==score);
        rill_pick(z,a,65531,b,n);
        rill_main(x,dst,n);
        for (unsigned i=0; i<n; ++i) {
            assert(z[i]==65531);
            assert(dst[i]==(x[i]==128));
        }
    }
}
""")
        sp.run(["gcc","-O2","-Werror","caller.c","new.s","-o","caller"],
               cwd=self.d,check=True,timeout=20)
        sp.run([self.d/"caller"],cwd=self.d,check=True,timeout=10)
