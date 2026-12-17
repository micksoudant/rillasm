"""Integration with the playable game, independent of SDL, Cairo and browsers."""
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
GAME=ROOT/"demos/last-berth"
BENCH=ROOT/"bench/agent-game"
RILL=ROOT/"rill"


class Voyage(unittest.TestCase):
    def test_direct_hint(self):
        for target in ("portable","x86-64"):
            p=sp.run([RILL,"asm",GAME/"rules.rk","--target",target,"--backend","direct"],
                     capture_output=True,text=True)
            self.assertEqual(p.returncode,1)
            self.assertIn("--target avx2",p.stderr)

    def test_recorded_calls_and_routes(self):
        with tempfile.TemporaryDirectory() as d:
            for inline in (False, True):
                def run(*args):
                    return sp.check_output(args,cwd=d,timeout=30,text=True)
                run(RILL,"header",GAME/"rules.rk",*(["--inline"] if inline else []),"-o","rules.h")
                link=[]
                if not inline:
                    run(RILL,"obj",GAME/"rules.rk","-o","rules.o")
                    link=["rules.o"]
                for test in ("oracle","routes"):
                    run("gcc","-O2","-std=c11","-I.","-I",GAME,BENCH/(test+".c"),*link,"-o",test)
                    result=run("./"+test,"dump")
                    if test=="oracle":
                        self.assertEqual(result,(BENCH/"calls.csv").read_text())
                    else:
                        self.assertIn("144 last watch wins",result)

    def test_live_voyage_and_pigment(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("rules", "pigment"):
                sp.run([RILL,"header",GAME/(name+".rk"),"--inline","-o",name+".h"],
                       cwd=d,check=True)
            test=r"""
#include <assert.h>
#include "voyage.h"
#include "oracle.h"
int main(void) {
    assert(verifyRules()==65620 && verifyPigment()==65536);
    reset(7);
    assert(replay("1111.218;2.125;") && g.hp==MAXHP);
    reset(17);
    assert(replay("11113.90;1.180;12.120;b.30;a.60;1.30;11111121121113.90;1.180;12.30;4.60;3.29;"));
    assert(g.screen==END && g.result==HOME && g.count==2 && g.spent==8);
    assert(digest()==0x38f6baf4);
    reset(17);
    assert(replay("1111.1226;") && g.screen==END && g.result==SUNK);
}
"""
            sp.run(["gcc","-O2","-std=c11","-ffp-contract=off","-I.","-I",GAME,
                    "-x","c","-","-lm","-o","live"],input=test,text=True,cwd=d,check=True)
            sp.run(["./live"],cwd=d,check=True,timeout=10)
