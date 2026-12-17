"""Known-task investigation. Include predictable inputs as a counterexample."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from study import HERE,score,build,digest,package,cases
from metrics import JS
from tasks import expected
sys.path.insert(0,str(HERE.parent))
from portfolio import setup,run_case,text_bytes


def compare(d):
    original=json.loads((HERE/"astra/answers.json").read_bytes())["1b"]
    report=setup()
    for i in range(1,5):
        old=next(e["source"] for e in original if e.get("task")==i)
        tuned=(HERE/f"tuned/{i}.rill").read_text()
        variants={"original":old,"tuned":tuned}
        if i in (1,2):
            # Hold names and unrelated statements fixed when isolating a rewrite.
            if i==2:
                variants["direct"]=tuned.replace("batch();","").replace('emit(m,"\\n")',"print(m)")
                variants["branch"]=tuned.replace("t=1;n=(n+1)*(x>=128)\n   if n>m:m=n",
                    "t=1\n   if x>=128:\n    n+=1\n    if n>m:m=n\n   else:n=0")
            else:
                variants["branch"]=tuned.replace("n=(n+1)*(x>=128)\n  if n>m:m=n",
                    "if x>=128:\n   n+=1\n   if n>m:m=n\n  else:n=0")
        cmds={}
        programs={}
        for name,src in variants.items():
            wd=d/f"{i}-{name}"
            wd.mkdir()
            results=score("short",i,src)
            if any(any(r.values()) for r in results.values()) or build("short",src,wd):
                raise ValueError((i,name,results))
            asm={}
            for target in ("x86-64","aarch64"):
                pair=[sp.check_output([package(m)/"rill","asm","main.rill","--target",target],cwd=wd)
                      for m in ("base","short")]
                if pair[0]!=pair[1]:
                    raise ValueError("assembly drift")
                asm[target]=digest(pair[0])
            cmds[name]=[wd/"app"]
            programs[name]=dict(source=digest(src),passed=54,assembly=asm)
            report["linked_text"][f"{i}/{name}"]=text_bytes(wd/"app")
        data,want=cases(i,"speed")[0]
        rows=[]
        for label,fixture in [("random",data),("flat",b"\x80"*len(data))]:
            result=run_case(d,label,fixture,cmds,rounds=15)
            if result["output"]!=digest(want if label=="random" else expected(i,fixture)):
                raise ValueError(label)
            rows.append(result)
        report["results"].append(dict(task=i,programs=programs,times=rows))
    return report


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        report=compare(Path(tmp))
    original=json.loads((HERE/"astra/answers.json").read_bytes())["1b"]
    texts=[e["source"] for e in original if e.get("task")]+[(HERE/f"tuned/{i}.rill").read_text() for i in range(1,5)]
    report["tokens"]=json.loads(sp.check_output(["node","-e",JS],input=json.dumps(texts).encode()))
    print(json.dumps(report,indent=2))
