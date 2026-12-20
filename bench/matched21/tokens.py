"""Count each observed event once and keep source costs separate."""
from replay import DATA, HERE, drafts, load, sp, json

def count(texts):
    program = """
const enc = require('js-tiktoken'), result = {};
const texts = JSON.parse(require('fs').readFileSync(0,'utf8'));
for (const name of ['o200k_base','cl100k_base']) {
    const tokenizer=enc.getEncoding(name);
    result[name]=texts.map(s=>tokenizer.encode(s).length);
}
console.log(JSON.stringify(result))
"""
    return json.loads(sp.check_output(["node","-e",program],input=json.dumps(texts).encode()))


def session(sid):
    events = load(HERE/str(sid)/"log.json")
    first = events[0]["stage"]
    prompt = (DATA/"prompt").read_text().rstrip().replace("ID",str(sid))
    rows = [(first,"instruction",prompt)]
    guide = ("original","short","rust")[(sid-1)%3]
    sources = iter(drafts(sid))
    for event in events:
        stage = event["stage"]
        kind = "get" if "get" in event else "send" if "built" in event else "task"
        rows.append((stage, kind, "python3 work/desk.py "+event["request"]))
        reply = event["reply"]
        if event["next"]==first+1 and stage==first:
            task = load(DATA/"tasks.json")[first]+"\n"
            assert reply.endswith(task)
            rows.append((stage+1,"brief",task))
            reply = reply.removesuffix(task)
        if kind=="send":
            _, files, previous = next(sources)
            for name in sorted(files):
                if files[name] != previous.get(name):
                    rows.append((stage,"source",files[name]))
        rows.append((stage,{"get":"discovery","send":"compiler","task":"brief"}[kind],reply))
    rows.append((first+1,"feedback",load(HERE/"feedback.json")[str(sid)]))
    return dict(arm=guide,model="Astra" if sid%2==(1 if sid<=6 else 0) else "Sol",
                seconds=events[-1]["end"]-events[0]["begin"],
                guides=sum("guide" in e.get("get",[]) for e in events),rows=rows)


if __name__ == "__main__":
    sessions = [session(i) for i in range(1,13)]
    counts = count([s for data in sessions for _,_,s in data["rows"]])
    index = 0
    for data in sessions:
        stages = data["stages"] = {}
        for stage,key,_ in data.pop("rows"):
            values = stages.setdefault(stage,{})
            for encoding, sizes in counts.items():
                detail = values.setdefault(encoding,{"total":0})
                detail[key] = detail.get(key,0)+sizes[index]
                if key!="source":
                    detail["total"]+=sizes[index]
            index+=1
    print(json.dumps(sessions,indent=2))
