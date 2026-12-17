"""Measure unchanged, archived edits and all responses from a specified compiler."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

BENCH=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BENCH/"replay"))
import trial


def read(name):
    return json.loads((BENCH/(name+".json")).read_bytes())


def counts(strings):
    js="""const {getEncoding}=require('js-tiktoken'),texts=JSON.parse(require('fs').readFileSync(0,'utf8'))
    console.log(JSON.stringify(Object.fromEntries(['o200k_base','cl100k_base'].map(k=>{
        const t=getEncoding(k);return [k,texts.map(s=>t.encode(s).length)]}))))"""
    raw=sp.check_output(["node","-e",js],input=json.dumps(strings).encode())
    return {k:dict(zip(strings,v,strict=True)) for k,v in json.loads(raw).items()}


def profile(package,compact):
    skill=package/"skills/rillasm"
    card=(skill/"SKILL.md").read_text()
    answers=read("replay/answers")
    fields={}
    instruction=(trial.HERE/"instructions.txt").read_text()
    if compact:
        instruction=instruction.replace("--json","-q").replace("--name step","--name step -q")
    for author,events in answers.items():
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            trial.files(d)
            parts={"instructions":instruction}
            # This replay is deliberately paired one-to-one with the frozen calls.
            if sorted(e["args"][0] for e in events)!=["check","open","symbols","test"]:
                raise ValueError("unexpected session structure")
            for event in events:
                args=event["args"]
                key=args[0]
                cmd=("./rill " if key in trial.COMMANDS else "./")+" ".join(args)
                if compact and key in trial.COMMANDS:
                    args=[arg if arg!="--json" else "-q" for arg in args]
                    if key=="symbols":
                        args.append("-q")
                    cmd="./rill "+" ".join(args)
                    if key=="test":
                        (d/"main.rill").write_text(event["source"])
                    status,msg=trial.execute(package,d,args)
                else:
                    status,msg=trial.reply(package,d,args,event["source"])
                if status!=event["status"] or (not compact and msg!=event["output"]):
                    raise ValueError((author,key,msg))
                if key=="symbols" and compact and "step(z:u64,x:u8,a:u8)->u64" not in msg:
                    raise ValueError(msg)
                if key=="check" and compact and ("E_ARITY" not in msg or "6:6" not in msg):
                    raise ValueError(msg)
                if key=="test" and compact and msg!="ok 6\n":
                    raise ValueError(msg)
                parts[key+"_command"]=cmd
                parts[key]=msg
                if event["source"]:
                    parts["source"]=event["source"]
                if key=="test" and any(trial.score(package,d,event["source"]).values()):
                    raise ValueError("hidden case failure")
            fields[author]=parts
    refs={p.name:p.read_text() for p in sorted((skill/"references").iterdir()) if p.is_file()}
    lengths=counts(list(dict.fromkeys([card,*refs.values(),*(s for row in fields.values() for s in row.values())])))
    report={"skill_sha256":hashlib.sha256(card.encode()).hexdigest(),"compact":compact,
            "checks":len(answers)*len(trial.TARGETS)*(len(trial.PUBLIC)+len(trial.hidden()))}
    for enc,length in lengths.items():
        authors={k:{part:length[text] for part,text in parts.items()} for k,parts in fields.items()}
        for k,a in authors.items():
            if not compact and sum(a.values())!=read("replay/cost")[enc]["authors"][k]["total"]:
                raise ValueError("accounting drift")
        report[enc]={"authors":authors,"skill":length[card],
                     "reference_tokens":{k:length[t] for k,t in refs.items()},
                     "per_correct":sum(sum(a.values()) for a in authors.values())/len(authors)}
    return report


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[2] not in ("baseline","compact"):
        raise SystemExit("profile.py PACKAGE baseline|compact")
    print(json.dumps(profile(Path(sys.argv[1]).resolve(),sys.argv[2]=="compact"),indent=2))
