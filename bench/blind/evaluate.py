"""Held-out checks. Run only after all submissions are locked."""
import sys
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent))
from portfolio import *


def fingerprint(root):
    return sha(b"".join(str(p.relative_to(root)).encode()+b"\0"+bytes.fromhex(sha(p.read_bytes()))
                        for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts))


def cases():
    for needle in ["","a","aa","-x","abc","é","a"*64,"a"*65+"b"]:
        for data in [b"",b"\n",b"\n\n",b"aaaaa",b"\0aa\naaaa\n-a",b"abc\naabc\nabc",b"-x\x00\n-x\n",
                     "élan\né".encode(),b"a"*63+b"\n"+b"a"*64+b"\naaa",b"a"*131071+b"bc\n\n",
                     b"x"*1048577+b"abca"+b"a"*65+b"b",random.Random(951).randbytes(33333)]:
            yield needle,data
    for n in (63,64,65,8192,65536,131072,262144):
        yield "abc",b"-"*(n-1)+b"abc\0\nabc\n"
        yield "aba",b"a"*(n-2)+b"ab\na\n"
    yield "aaaaabaaaaa",b"a"*200000+b"\n"


def evaluate():
    report=setup()
    old=Path(sys.argv[1]).resolve()
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        cmds={}
        for tag in ["a","b","c","reference"]:
            root=old if tag=="a" else ROOT
            src=base/tag
            entry=results[tag]={}
            for rev in (["solution"] if tag=="reference" else ["first","solution"]):
                file=src/(rev+".rill") if tag!="reference" else ROOT/"apps/grep.rill"
                exe=d/(tag+rev)
                p=sp.run([root/"rill","build",file,"-o",exe],capture_output=True)
                row=entry[rev]=dict(sha256=sha(file.read_bytes()),built=p.returncode==0,passed=0,total=0,failures=[])
                if p.returncode: continue
                for i,(needle,data) in enumerate(cases()):
                    lines=data.split(b"\n")
                    if not lines[-1]: lines.pop()
                    count=sum(needle.encode() in l for l in lines)
                    oracle=(int(count==0),f"{count}\n".encode())
                    g=sp.run(["grep","-aFc","--",needle],input=data,capture_output=True,timeout=4)
                    assert (g.returncode,g.stdout)==oracle
                    row["total"]+=1
                    try:
                        a=sp.run([exe,needle],input=data,capture_output=True,timeout=4)
                        ok=(a.returncode,a.stdout)==oracle
                    except sp.TimeoutExpired: ok=False
                    if ok: row["passed"]+=1
                    else: row["failures"].append(i)
                if rev=="solution" and not row["failures"]: cmds[tag]=exe
        report["checks"]=results
        row=b"OKAY,"+b"a"*58+b","+b"b"*63+b"\n"
        data=((b"ERR!"+row[4:])+row*99)*2000
        for needle in ["ERR","not-found","aa"]:
            commands={"gnu":["grep","-aFc","--",needle],**{k:[v,needle] for k,v in cmds.items()}}
            report["results"].append(run_case(d,needle,data,commands,status=int(needle=="not-found")))
    print(json.dumps(report,indent=2))


if __name__=="__main__": evaluate()
