"""One unseen two-file streaming repair. Run only trusted participants' drafts."""
import ast
import fcntl
import hashlib
from itertools import product
import json
import os
from pathlib import Path
import random
import shlex
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from agent.dense import unpack
import build

MODES = ("plain", "dense")
MODELS = ("astra", "sol")
ASSIGN = {}
pairs = list(product(MODELS, MODES))
rng = random.Random(7411)
for start in (71, 75, 79):
    rng.shuffle(pairs)
    ASSIGN.update(zip(map(str, range(start, start+4)), pairs))
PROMPT = "Read only work/decision/run/{}/card. Follow it. No other access or delegation."
START = {
    "plain": """@export
def peak(r:u8,l:u8,m:u8)->u64:
 return 1 if m<l and m<r else 0
""",
    "dense": """@export
def peak(r:u8,l:u8,m:u8)->u64{=1 if m<l and m<r else 0}
"""
}
EXAMPLE = {
    "plain": """from demo import weight
def main():
 n=0;p:u8=0
 for b in chunks(61):
  for x in b:
   if x>p:n+=weight(x,p)
   else:n+=1
   p=x
 print(n)
 return 0
""",
    "dense": """from demo import weight
{n=0;p:u8=0;@b:chunks(61){@x:b{?x>p{n+=weight(x,p)}:{n+=1}p=x}}print(n);=0}
"""
}
MAIN = {
    "plain": """from shape import peak
def main():
 n=0;t=0;l:u8=0;m:u8=0
 for b in chunks(61):
  for x in b:
   if x==255:t=0
   else:
    if t>=2:n+=peak(x,l,m)
    l=m;m=x;t+=1
 print(n)
 return 0
""",
    "dense": """from shape import peak
{n=0;t=0;l:u8=0;m:u8=0;@b:chunks(61){@x:b{?x==255{t=0}:{?t>=2{n+=peak(x,l,m)}l=m;m=x;t+=1}}}print(n);=0}
"""
}
SPLIT = "---\n"
PUBLIC = [b"", bytes([2,4,0]), bytes([1,0,2,255,1,6,3,1])]
# A different function with the same signature tests caller data flow independently.
WEIGHT = "u64(l)*65536+u64(m)*256+u64(r)"
PROBE = "@export\ndef peak(r:u8,l:u8,m:u8)->u64:\n return "+WEIGHT+"\n"


def sha(s):
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


def card(key):
    mode = ASSIGN[key][1]
    return f"""In work/decision/run/{key} submit via ./put with a quoted heredoc. Only that command. Send both full files with a line --- between, no Markdown. On error retry once. Then reply only done.
RillASM. Minimize tokens. Integers default u64, bytes u8. Types must match. print adds LF. Example entry
{EXAMPLE[mode]}Task. First file main imports peak from shape. Stream binary stdin via chunks(61) with constant space. Byte 255 separates records. Within each record sum peak(r,l,m) once per overlapping triple (l,m,r) in that order of bytes, spanning chunks. Print one total across all records, zero for none.
Second file shape. Keep export and signature. Change peak to return 1 exactly when m>l and m>=r, otherwise 0.
{START[mode]}"""


def reference(mode):
    return MAIN[mode] + SPLIT + START[mode].replace("m<l and m<r","m>l and m>=r")


def hidden():
    yield from [b"\x00", b"\xff", b"\x02\x01", b"\x01\x02\x02", b"\x02\x02\x01",
                b"\x00\xfe\xff\x00", b"\xff"*200, bytes(range(256))*9,
                bytes([1,5,0,5,1,5,2])*101, b"\x01"*60 + b"\x02\x02",
                b"\x01"*59 + b"\x02\x01", b"\x00\xff\x02\x01"*400]
    rng = random.Random(12518)
    for n in (60,61,62,121,122,123,4097,65536,65537):
        yield rng.randbytes(n)
        yield bytes(rng.choices([0,2,3,7,254,255], k=n))


def oracle(data, probe=False):
    triples = (t for rec in data.split(b"\xff") for t in zip(rec,rec[1:],rec[2:]))
    total = sum(int.from_bytes(bytes(t),"big") if probe else t[0]<t[1] and t[1]>=t[2] for t in triples)
    return f"{total}\n".encode()


def decode(mode, raw):
    if raw.count("\n"+SPLIT)!=1:
        raise ValueError("use --- between files")
    main, shape = raw.split("\n"+SPLIT)
    main += "\n"
    if mode=="dense":
        main,shape = unpack(main),unpack(shape)
    src,dep = ast.parse(main),ast.parse(shape)
    if not any(isinstance(n,ast.ImportFrom) and n.module=="shape" and
               any(a.name=="peak" for a in n.names) for n in src.body):
        raise ValueError("import peak from shape")
    calls = [n.func.id for n in ast.walk(src) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
    if not {"chunks","peak"}.issubset(calls):
        raise ValueError("use chunks and peak")
    template = ast.parse(PROBE).body[0]
    matches = [f for f in dep.body if isinstance(f,ast.FunctionDef) and f.name=="peak"]
    if len(matches)!=1:
        raise ValueError("define peak")
    matches[0].body = template.body
    if ast.dump(matches[0]) != ast.dump(template):
        raise ValueError("keep peak export and signature")
    return main,shape


def compile_pair(d, main, shape, target):
    (d/"main.rill").write_text(main)
    (d/"shape.rill").write_text(shape)
    cmd = [ROOT/"rill","build","main.rill","--target",target,"-o","app","--json"]
    p = sp.run(cmd,cwd=d,capture_output=True,timeout=30)
    if p.returncode:
        e = json.loads(p.stderr)["error"]
        if e["code"] in ("E_GCC","E_TOOLCHAIN","E_CPU"):
            raise RuntimeError(e)
        return e["code"]+" "+e["message"][:90]
    return ""


def judge(d,target,inputs,probe=False):
    for i,b in enumerate(inputs):
        try:
            p = sp.run([*build.runner(target),d/"app"],cwd=d,input=b,capture_output=True,timeout=3)
        except sp.TimeoutExpired:
            return f"timeout {i}"
        if p.returncode or p.stderr or p.stdout!=oracle(b,probe):
            return f"case {i} expected {oracle(b,probe).decode().strip()}"
    return ""


def evaluate(mode, raw, full=False):
    try:
        main,shape = decode(mode,raw)
    except (ValueError,SyntaxError) as e:
        return dict(error=str(e)[:100])
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for t in (("x86-64","aarch64") if full else ("x86-64",)):
            error=compile_pair(d,main,shape,t)
            if error:
                return dict(error=error)
            row=results[t]=dict(public=judge(d,t,PUBLIC))
            if full:
                row["hidden"]=judge(d,t,hidden())
                row["asm"]=sha(sp.check_output([ROOT/"rill","asm","main.rill","--target",t],cwd=d))
                row["probe"]=compile_pair(d,main,PROBE,t) or judge(d,t,[*PUBLIC,*hidden()],True)
    return results


def feedback(result):
    msg = result.get("error") or result["x86-64"]["public"]
    return (msg or "ok")+"\n"


def passed(result):
    return "error" not in result and all(not any(r[k] for k in ("public","hidden","probe"))
                                        for r in result.values())


def freeze():
    refs={m:evaluate(m,reference(m),True) for m in MODES}
    if refs["plain"]!=refs["dense"] or not passed(refs["plain"]):
        raise ValueError(refs)
    src=reference("plain")
    variants={"reset":src.replace("chunks(61):","chunks(61):\n  t=0"),
              "strict":src.replace("m>=r","m>r"),
              "swap":src.replace("peak(x,l,m)","peak(l,x,m)"),
              "delimiter":src.replace("x==255","x==254"),
              "inline":src.replace("n+=peak(x,l,m)","n+=1 if m>l and m>=x else 0")
                          .replace("print(n)","n+=peak(u8(0),u8(0),u8(0))\n print(n)")}
    mutants={k:evaluate("plain",v,True) for k,v in variants.items()}
    for k,out in mutants.items():
        if "error" in out or any(not r["probe" if k=="inline" else "hidden"] for r in out.values()):
            raise ValueError((k,out))
    return dict(assign=ASSIGN,packets={k:sha(card(k)) for k in ASSIGN},
                prompts={k:sha(PROMPT.format(k)) for k in ASSIGN},
                cases=[[sha(b),sha(oracle(b)),sha(oracle(b,True))] for b in [*PUBLIC,*hidden()]],
                references=refs,mutants=mutants,script=sha(HERE.joinpath("study.py").read_bytes()))


def prepare(root):
    for k in ASSIGN:
        d=root/k
        d.mkdir(parents=True)
        (d/"card").write_text(card(k))
        env="".join(f"export {v}={shlex.quote(os.environ[v])}\n" for v in ("PATH","TMPDIR") if v in os.environ)
        put=d/"put"
        put.write_text("#!/bin/sh\n"+env+"exec python3 -B "+shlex.quote(str(HERE/"study.py"))+" put "+k+"\n")
        put.chmod(0o700)


def submit(key):
    if Path.cwd().name!=key:
        raise ValueError("wrong directory")
    with open(".lock","a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        path=Path("log.json")
        rows=json.loads(path.read_bytes()) if path.exists() else []
        if len(rows)>=2 or (rows and rows[-1]["reply"]=="ok\n"):
            raise ValueError("closed")
        raw=sys.stdin.read()
        reply=feedback(evaluate(ASSIGN[key][1],raw))
        rows.append(dict(raw=raw,reply=reply))
        path.write_text(json.dumps(rows,indent=2))
        sys.stdout.write(reply)


def collect(root):
    out={}
    for key in ASSIGN:
        if (root/key/"card").read_text()!=card(key):
            raise ValueError(key)
        path=root/key/"log.json"
        out[key]=json.loads(path.read_bytes()) if path.exists() else []
    return out


def replay(rows):
    if rows.keys()!=ASSIGN.keys():
        raise ValueError("assignments")
    scores={}
    for key,events in rows.items():
        if len(events)>2 or (len(events)>1 and events[0]["reply"]=="ok\n"):
            raise ValueError(key)
        results=scores[key]=[]
        for event in events:
            res=evaluate(ASSIGN[key][1],event["raw"],True)
            if event["reply"]!=feedback(res):
                raise ValueError((key,res))
            results.append(dict(source=sha(event["raw"]),passed=passed(res),results=res))
    return scores


def metrics(rows,scores):
    if rows.keys()!=scores.keys() or rows.keys()!=ASSIGN.keys():
        raise ValueError("coverage")
    items={}
    outcome={}
    for k,events in rows.items():
        for e,r in zip(events,scores[k],strict=True):
            if sha(e["raw"])!=r["source"] or r["passed"]!=passed(r["results"]):
                raise ValueError(k)
        outcome[k]=dict(first=bool(scores[k] and scores[k][0]["passed"]),
                        final=bool(scores[k] and scores[k][-1]["passed"]),attempts=len(events))
        items[k]=dict(prompt=[PROMPT.format(k)],packet=[card(k)],commands=["cat card"]+["./put"]*len(events),
                      payload=[e["raw"] for e in events],feedback=[e["reply"] for e in events],closing=["done"])
    texts=list(dict.fromkeys(t for d in items.values() for group in d.values() for t in group))
    js="""const tok=require("js-tiktoken"),s=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const out={};for(const k of ["o200k_base","cl100k_base"]){
    const t=tok.getEncoding(k);out[k]=s.map(x=>t.encode(x,[],[]).length)}
    console.log(JSON.stringify(out))"""
    report={"outcome":outcome}
    for enc,ns in json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode())).items():
        costs=dict(zip(texts,ns,strict=True))
        authors={}
        for k,fields in items.items():
            parts={f:sum(costs[x] for x in v) for f,v in fields.items()}
            authors[k]=dict(parts=parts,total=sum(parts.values()),final_source=costs[fields["payload"][-1]] if rows[k] else 0)
        groups={}
        for model in MODELS:
            for mode in MODES:
                ids=[k for k,a in ASSIGN.items() if a==(model,mode)]
                total=sum(authors[k]["total"] for k in ids)
                n=sum(outcome[k]["final"] for k in ids)
                groups[model+"-"+mode]=dict(first=sum(outcome[k]["first"] for k in ids),final=n,
                    total=total,per_correct=total/n if n else None,final_source=sum(authors[k]["final_source"] for k in ids))
        report[enc]=dict(authors=authors,groups=groups)
    return report


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    if cmd=="put":
        submit(*args)
    elif cmd=="prepare":
        prepare(Path(args[0]))
    else:
        if cmd=="freeze":
            result=freeze()
        elif cmd=="collect":
            result=collect(Path(args[0]))
        elif cmd in ("replay","metrics"):
            result={"replay":replay,"metrics":metrics}[cmd](*(json.loads(Path(p).read_bytes()) for p in args))
        else:
            raise ValueError(cmd)
        print(json.dumps(result,indent=2))
