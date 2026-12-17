"""Time trusted, reviewed final submissions on Linux x86-64. Run shards serially."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
from statistics import median
import subprocess as sp
import sys
import tempfile
import time

from spec import MODES, OLD, cases, repo
from study import compile_app

here=Path(__file__).resolve().parent
sys.path.insert(0,str(repo/"bench"))
from portfolio import run_case, setup, sha, text_bytes


def finalists(authors,i):
    entries={}
    for r in authors:
        mode=r["mode"]
        if mode not in MODES: raise ValueError(mode)
        drafts=r["tasks"].get(str(i),[])
        if not drafts or drafts[-1]["hidden"] is not True: continue
        key=mode+"/"+str(r["id"])
        if key in entries or (mode=="old" and i not in OLD):
            raise ValueError((key,i))
        entries[key]=(mode,drafts[-1]["source"])
    return entries


def summarize(row,entries):
    groups={}
    for mode in MODES:
        keys=[k for k,(m,_) in entries.items() if m==mode]
        if keys:
            groups[mode]=dict(n=len(keys),build_ms=median(row["median_build_ms"][k] for k in keys),
                              runtime_ms=median(row["median_ms"][k] for k in keys),
                              peak_kib=median(row["peak_kib"][k] for k in keys))
    for stats in groups.values():
        for field in ("build_ms","runtime_ms"):
            stats["peer_over_mode_"+field]={peer:round(groups[peer][field]/stats[field],6)
                for peer in ("rust","go","old") if peer in groups}
    return groups


def measure(report,i,entries,d,rss):
    (data,expected),=cases(i,"speed")
    if not entries:
        return dict(task=i,skipped="no passing final draft",by_mode={})
    (d/"in").write_bytes(data)
    def check(cmd):
        with (d/"in").open("rb") as src,(d/"out").open("wb") as dst:
            p=sp.run(cmd,cwd=d,stdin=src,stdout=dst,stderr=sp.PIPE,timeout=120,check=True)
        if (d/"out").read_bytes()!=expected:
            raise ValueError((i,cmd,"speed output differs from oracle"))
        return p.stderr

    order=list(entries)
    builds={k:[] for k in order}
    commands={}
    rng=random.Random(10130+i)
    for turn in range(4):
        rng.shuffle(order)
        for j,k in enumerate(order):
            mode,source=entries[k]
            folder=d/f"build-{turn}-{j}"
            folder.mkdir()
            start=time.perf_counter_ns()
            exe=compile_app(mode,i,source,folder)
            ms=(time.perf_counter_ns()-start)/1e6
            check([exe])
            if turn: builds[k].append(ms)
            commands[k]=[exe]
    row=run_case(d,str(i),data,commands,rounds=7)
    if row["output"]!=sha(expected): raise ValueError((i,"timed output differs from oracle"))
    report["linked_text"][str(i)]={k:text_bytes(cmd[0]) for k,cmd in commands.items()}
    row.update(task=i,sources={k:sha(s.encode()) for k,(_,s) in entries.items()},
               build_ms=builds,median_build_ms={k:median(v) for k,v in builds.items()},
               peak_kib={k:int(check([rss,*cmd])) for k,cmd in commands.items()},
               executable_bytes={k:cmd[0].stat().st_size for k,cmd in commands.items()})
    row["by_mode"]=summarize(row,entries)
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks",nargs="*",type=int,metavar="TASK")
    parser.add_argument("--answers",type=Path,default=here/"answers.json")
    args=parser.parse_args()
    tasks=args.tasks or list(range(1,11))
    if len(set(tasks))!=len(tasks) or any(t not in range(1,11) for t in tasks):
        parser.error("Use distinct task numbers from 1 to 10")
    if sys.platform!="linux" or platform.machine()!="x86_64":
        parser.error("Use a native Linux x86-64 host")
    raw=args.answers.read_bytes()
    authors=json.loads(raw)
    report=setup()
    report.update(answers_sha256=sha(raw),rust=sp.check_output(["rustc","-V"],text=True).strip(),
        go=sp.check_output(["go","version"],text=True).strip(),goamd64=os.environ.get("GOAMD64","v1"),
        build_method="One warm-up and three shuffled timed builds per passing final draft in fresh directories. Includes source staging, expansion, compiler and link. Warm dependencies, possible Go cache reuse.",
        execution="Every build checked on speed input. Last binary per author measured after one runtime warm-up, seven shuffled trials. Includes caller, startup and I/O. Peak KiB from one additional wait4 run.",
        summary="Per mode, median over passing authors of individual medians. Ratios divide peer by mode. Failures excluded. Compare success rates separately. One fixture per task.")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        rss=root/"rss"
        sp.run(["gcc","-O2",here.parent/"jpeg/rss.c","-o",rss],check=True)
        for i in tasks:
            entries=finalists(authors,i)
            print(f"Task {i}, {len(entries)} passing finals",file=sys.stderr,flush=True)
            with tempfile.TemporaryDirectory(dir=root) as d:
                report["results"].append(measure(report,i,entries,Path(d),rss))
    print(json.dumps(report,separators=(",",":")))


if __name__=="__main__":
    main()
