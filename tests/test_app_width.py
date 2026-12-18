"""Narrow input promotion and the point at which arithmetic widens on native apps."""
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Width(unittest.TestCase):
    def test_examples(self):
        card=(ROOT/"skills/rillasm/NATIVE.md").read_text().split("```")[1]
        cases="""
        pub main():i32{
            u8 x=255,y=255;
            if(x+y!=510||u8(x+y)!=254)return 1;
            u16 w=65535,b=0;
            if(b-w!=-65535)return 2;
            if(u64(w)*w!=4294836225u)return 3;
            if(i64(w*w)!=-131071)return 4;
            if(u64(w*w)==4294836225u)return 5;
            u32 c=4294967295u;
            if(c*c!=1||u64(c)*c!=18446744065119617025u)return 6;
            u16 samples[]={1,65535};
            if(f(samples,0,c)!=0||f(samples,2,c)!=281474976645120)return 7;
            i32 hi=2147483647,lo=-2147483647-1;
            u64 d=u64(i64(hi)-lo);
            if(d*d!=18446744065119617025u)return 8;
            set(-1,1,1);set(8,1,1);set(7,inc(1),5);
            if(a[7].x!=2||a[7].y!=5)return 9;
            if((c&4!=0)!=1||u64(x)<<40!=280375465082880)return 10;
            return 0;
        }
        """
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"unit.ra").write_text(card+cases)
            for flags in ([],["--dev"]):
                sp.run([ROOT/"rill","app","unit.ra","--emit","exe","-o","run",*flags],
                       cwd=d,check=True,timeout=20)
                sp.run(["./run"],cwd=d,check=True,timeout=5)
