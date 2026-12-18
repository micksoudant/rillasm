from pathlib import Path
import subprocess as sp
import tempfile
import sys

CASES={
    "rate":"""pub main():i32{Rate r={65535,65535,4294967295u};if(quote(&r)!=8589803520)return 1;
    Rate z={0,7,28};if(quote(&z)!=28)return 2;Rate a={37,53,456};return quote(&a)!=2417;}""",
    "delta":"""pub main():i32{Reading a={65535,0},b={0,65535},c={55,55};
    return readDiff(&a)!=-65535||readDiff(&b)!=65535||readDiff(&c)!=0;}"""
}


def check(rill,name,answer):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        (path/"answer.ra").write_text(answer)
        (path/"unit.ra").write_text(Path(__file__).with_name(name+".ra").read_text())
        (path/"test.ra").write_text(CASES[name])
        args=[rill,"app","unit.ra","answer.ra","test.ra"]
        for cmd in (args,args+["--emit","exe","-o","run"]):
            result=sp.run(cmd,cwd=d,capture_output=True,text=True,timeout=10)
            if result.returncode:
                return result.stderr.strip()[:400]
        if sp.run(["./run"],cwd=d,timeout=5).returncode:
            return "Wrong result on independent cases"
        return "PASS"


if __name__=="__main__":
    print(check(Path(sys.argv[1]).resolve(),sys.argv[2],sys.stdin.read()))
