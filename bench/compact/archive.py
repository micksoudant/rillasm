"""Replay the three frozen ternary cohorts through the standalone kernel frontend."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from agent.kernel import compile_source
import build

ROUTES = {"x86":("gcc","x86-64"),"direct":("direct","avx2"),"arm":("gcc","aarch64")}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def packets():
    for cohort in ("A","edits/answers","guided/answers"):
        data = json.loads((ROOT/"bench/syntax"/(cohort+".json")).read_bytes())
        for slot,row in data.items():
            if row["mode"]!="ternary":
                continue
            draft, = row["events"]
            src = draft["payload"]
            if cohort!="A":
                revision,*bodies = src.splitlines()
                if revision!="v7":
                    raise ValueError(slot)
                # Reattach the fixed declaration supplied in each edit card.
                starters = row["packet"]["starter"].splitlines()
                lines = []
                for starter,body in zip(starters,bodies,strict=True):
                    head = re.match(r"[a-z]+ [a-z]+(?::=|=)",starter)
                    lines.append(head[0]+body)
                src = "\n".join(lines)+"\n"
            yield slot,src,draft["score"]


def replay():
    results = {}
    for slot,src,score in packets():
        _,funcs = compile_source(src)
        if len(funcs)!=7 or not all(score["ok"]) or sha(build.header(funcs))!=score["header"]:
            raise ValueError((slot,"interface"))
        hashes = {}
        for tag,(backend,target) in ROUTES.items():
            asm,_ = build.assemble(funcs,backend,target,4)
            hashes[tag] = sha(asm)
            if score["routes"][tag]!=dict(asm=hashes[tag],passed="1111111"):
                raise ValueError((slot,tag))
        results[slot] = dict(input=sha(src),header=score["header"],assembly=hashes)
    if len(results)!=18:
        raise ValueError("coverage")
    return results


if __name__=="__main__":
    print(json.dumps(replay(),indent=2))
