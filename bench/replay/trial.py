"""Fresh release installation task. Use only with trusted authors and packages."""
import hashlib
import json
from pathlib import Path
import random
import shlex
import shutil
import subprocess as sp
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
LIMIT=8
NAMES=("one","two","three")
COMMANDS={"check": ["check",".","--json"],"symbols":["symbols",".","--name","step"],
          "test":["test",".","--json"]}
BRIEF="""Repair and extend this streaming fingerprint. Keep the import and use step exactly once per qualifying pair. Feed it the running state z, the current byte x and the previous byte a in its declared positional order. Start z at zero. Process consecutive adjacent pairs of the whole byte stream, including across chunk boundaries. For equal bytes leave z unchanged. Otherwise update z to the result of step. Always advance the previous byte. The first byte has no pair. Keep chunks(17) and constant memory. Print the final unsigned decimal z and a newline, including for empty input. Return zero. No other I/O or helpers. References available via ./ref are apps.md, contract.md, language.md and signatures.txt.
"""
HELPER="""@export
def step(z,x:u8,a:u8)->u64:
    return (z*65537+u64(x)*257)^u64(a)
"""
START="""from update import step
def main():
 z=0
 for b in chunks(17):
  for x in b:
   z=step(z,x)
 print(z)
 return 0
"""
REF=START.replace(" z=0"," z=0\n a:u8=0\n seen=0").replace(
    "   z=step(z,x)","   if seen and x!=a:z=step(z,x,a)\n   a=x\n   seen=1")
PUBLIC=[b"",b"p",b"aa",b"aba",b"abracadabra",b"\x00\nA"]
TARGETS=("x86-64","portable","dispatch","aarch64")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected(data):
    state=0
    for a,x in zip(data,data[1:]):
        if a!=x:
            state=((state*65537+x*257)^a)&0xffffffffffffffff
    return str(state).encode()+b"\n"


def hidden():
    rng=random.Random(31037)
    return [b"\x00\xff",bytes(range(256)),b"q"*17+b"p"*20,b"\xff"*1025,b"x"*16+b"yyzz",
            b"n"*34+b"\x00",b"\0"*17+b"a",b"Abc"*65537]+[
            rng.randbytes(n) for n in (2,3,7,16,17,18,33,34,35,63,64,65,257,4095,4096,4097,65536,65537)]


def files(d):
    (d/"main.rill").write_text(START)
    (d/"update.rill").write_text(HELPER)
    cases=[dict(stdin=x.decode(),stdout=expected(x).decode()) for x in PUBLIC]
    (d/"rill.json").write_text(json.dumps(dict(version=1,entry="main.rill",tests=cases)))


def execute(package,d,args):
    p=sp.run([package/"rill",*args],cwd=d,capture_output=True,timeout=30)
    # Scrub only the ephemeral directory in diagnostics and symbol responses.
    result=(p.stdout+p.stderr).decode().replace(str(d)+"/","")
    return p.returncode,result


def reply(package,d,args,source):
    skill=package/"skills/rillasm"
    if args==["open"]:
        return 0,(skill/"SKILL.md").read_text()+"\n"+BRIEF+"\n"+START
    if len(args)==2 and args[0]=="ref" and args[1] in ("apps.md","contract.md","language.md","signatures.txt"):
        return 0,(skill/"references"/args[1]).read_text()
    if args not in COMMANDS.values():
        raise ValueError(args)
    if args==COMMANDS["test"]:
        (d/"main.rill").write_text(source)
    return execute(package,d,args)


def session(package):
    d=Path.cwd()
    log=d/".events"
    events=json.loads(log.read_text()) if log.exists() else []
    args=sys.argv[3:]
    if bool(events)==(args==["open"]):
        raise ValueError("open once before using the package")
    calls=[r for r in events if r["args"] in COMMANDS.values()]
    if len(calls)>=LIMIT or any(r["args"]==COMMANDS["test"] and r["status"]==0 for r in calls):
        raise ValueError("session ended")
    source=sys.stdin.read() if args==COMMANDS["test"] else ""
    start=time.monotonic_ns()
    status,output=reply(package,d,args,source)
    now=time.monotonic_ns()
    events.append(dict(args=args,source=source,status=status,output=output,ms=(now-start)/1e6,
                       elapsed_ms=(now-(events[0]["start"] if events else start))/1e6))
    if not calls and len(events)==1:
        events[0]["start"]=start
    log.write_text(json.dumps(events))
    sys.stdout.write(output)
    return status


def prepare(package,root):
    for name in NAMES:
        d=root/name
        d.mkdir(parents=True)
        files(d)
        for tag in ("open","ref","rill"):
            prefix=shlex.join([sys.executable,"-B",str(Path(__file__).resolve()),"session",str(package)])
            cmd=d/tag
            cmd.write_text("#!/bin/sh\nexec "+prefix+(" "+tag if tag!="rill" else "")+' "$@"\n')
            cmd.chmod(0o755)


def score(package,d,src):
    (d/"main.rill").write_text(src)
    results={}
    for target in TARGETS:
        status,msg=execute(package,d,["build",".","--target",target,"-o","out","--json"])
        if status:
            results[target]=dict(error=json.loads(msg)["error"]["code"])
            continue
        runner=[shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if target=="aarch64" else []
        passed=[]
        for data in PUBLIC+hidden():
            try:
                p=sp.run([*runner,"./out"],cwd=d,input=data,capture_output=True,timeout=5)
                passed.append(p.returncode==0 and not p.stderr and p.stdout==expected(data))
            except sp.TimeoutExpired:
                passed.append(False)
        results[target]=[i for i,ok in enumerate(passed) if not ok]
    return results


def freeze(package):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        files(d)
        err,msg=execute(package,d,COMMANDS["check"])
        assert err==1 and json.loads(msg)["error"]["code"]=="E_ARITY"
        rc,sym=execute(package,d,COMMANDS["symbols"])
        assert not rc and json.loads(sym)["symbols"]["update.step"]["order"]==["z","x","a"]
        good=score(package,d,REF)
        assert good==dict.fromkeys(TARGETS,[])
        bad={}
        for name,src in (("order",REF.replace("z,x,a","z,a,x")),("reset",REF.replace("  for x","  seen=0\n  for x")),
                         ("equal",REF.replace(" and x!=a","")),("first",REF.replace("seen=0","seen=1"))):
            bad[name]=score(package,d,src)
            assert all(isinstance(v,list) and any(i>=len(PUBLIC) for i in v) for v in bad[name].values())
        return dict(commit=json.loads((package/"MANIFEST.json").read_bytes())["commit"],
                    files={p.name:sha(p.read_bytes()) for p in (HERE/"trial.py",HERE/"instructions.txt",d/"rill.json",
                    package/"MANIFEST.json")},limit=LIMIT,authors=NAMES,starter=sha(START.encode()),
                    helper=sha(HELPER.encode()),reference=sha(REF.encode()),controls=bad,
                    public=len(PUBLIC),fixtures=[[sha(v),sha(expected(v))] for v in PUBLIC+hidden()])


def replay(package,answers):
    results={}
    if set(answers)!=set(NAMES):
        raise ValueError("assignments")
    for name,events in answers.items():
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            files(d)
            calls=[]
            scores=[]
            for e in events:
                args=e["args"]
                if args in COMMANDS.values():
                    calls.append(args[0])
                if reply(package,d,args,e["source"])!=(e["status"],e["output"]):
                    raise ValueError((name,args,"feedback drift"))
                if args==COMMANDS["test"]:
                    scores.append(dict(sha256=sha(e["source"].encode()),failures=score(package,d,e["source"])))
            if (events[0]["args"]!=["open"] or len(calls)>LIMIT or
                    set(calls[:calls.index("test")])!={"symbols","check"}):
                raise ValueError((name,calls))
            results[name]=dict(calls=calls,scores=scores)
    return results


if __name__=="__main__":
    action=sys.argv[1]
    package=Path(sys.argv[2]).resolve()
    if action=="session":
        sys.exit(session(package))
    if action=="prepare":
        prepare(package,Path(sys.argv[3]))
    elif action=="freeze":
        print(json.dumps(freeze(package),indent=2))
    elif action=="collect":
        rows={}
        for name in NAMES:
            events=json.loads((Path(sys.argv[3])/name/".events").read_bytes())
            del events[0]["start"]
            rows[name]=events
        print(json.dumps(rows,indent=2))
    elif action=="replay":
        print(json.dumps(replay(package,json.loads(Path(sys.argv[3]).read_bytes())),indent=2))
    else:
        raise ValueError(action)
