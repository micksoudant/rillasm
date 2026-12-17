"""Recompute the ten-task study's scores from recorded submissions without compiling them."""
import argparse
import itertools
import json
import math
from pathlib import Path
import random
from statistics import median
import subprocess as sp

HERE = Path(__file__).resolve().parent
TASKS = tuple(map(str, range(1, 11)))
OLD = ("1", "2", "3", "4", "5", "7", "8")
MODES = ("plain", "ascii", "han", "rust", "go", "old")
ENCODE = """
const fs=require("fs"), t=require("js-tiktoken");
const parts=JSON.parse(fs.readFileSync(0,"utf8")), out={};
for(const name of ["o200k_base","cl100k_base"]){
    const enc=t.getEncoding(name);
    out[name]=parts.map(s=>enc.encode(s,[],[]).length);
}
console.log(JSON.stringify(out))
"""


def validate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected author records")
    seen=set()
    for r in rows:
        key=(r["mode"], r["id"])
        if key in seen or key[0] not in MODES or not isinstance(r["packet"], str) or not r["packet"]:
            raise ValueError(("Author or packet",key))
        seen.add(key)
        assigned=OLD if key[0]=="old" else TASKS
        if not isinstance(r["tasks"],dict) or set(r["tasks"])-set(assigned):
            raise ValueError(("Task IDs",key))
        for task,attempts in r["tasks"].items():
            if not isinstance(attempts,list) or len(attempts)>8:
                raise ValueError(("Submission budget",key,task))
            for a in attempts:
                if not all(isinstance(a[k],str) for k in ("feedback","source")):
                    raise ValueError(("Missing text",key,task))
                flags=[a[k] for k in ("compiled","public","hidden")]
                if any(type(f)!=bool for f in flags) or flags!=sorted(flags,reverse=True):
                    raise ValueError(("Inconsistent outcome",key,task))
                for k in ("ms","elapsed_ms"):
                    v=a[k]
                    if type(v) not in (int,float) or not math.isfinite(v) or v<0:
                        raise ValueError(("Invalid time",key,task,k))


def histories(group, tasks=TASKS):
    return [r["tasks"].get(i,[]) for r in group for i in tasks]


def count_text(rows):
    # Deduplicate tokenizer work only. Charge repeated text every time it occurs.
    parts=dict.fromkeys(r["packet"] for r in rows)
    for attempts in histories(rows):
        for a in attempts:
            parts[a["source"]]=parts[a["feedback"]]=None
    raw=sp.check_output(["node","-e",ENCODE],text=True,input=json.dumps(list(parts)))
    return {encoding:dict(zip(parts,counts,strict=True)) for encoding,counts in json.loads(raw).items()}


def mid(values):
    data=list(values)
    return round(median(data),3) if data else None


def outcomes(h):
    attempts=[a for drafts in h for a in drafts]
    def passing(index):
        return sum(d[index]["hidden"] for d in h if d)
    return dict(first=passing(0),final=passing(-1),submissions=len(attempts),
                failed=sum(not a["hidden"] for a in attempts),
                missing=sum(not d for d in h),
                median_ms=mid(a["ms"] for a in attempts),
                first_correct_elapsed_ms=mid(next(a["elapsed_ms"] for a in d if a["hidden"])
                                             for d in h if any(a["hidden"] for a in d)))


def resample(n):
    # Exact for the planned three contexts. A larger replication uses seeded draws.
    if n<=5:
        return itertools.product(range(n),repeat=n)
    rng=random.Random(38491)
    return (rng.choices(range(n),k=n) for _ in range(10000))


def fraction(num,den):
    return round(num/den,6) if den else None


def estimate(sums,counts):
    # Include unsuccessful resamples at +infinity. They remain in the quantile ranks.
    draws=[]
    for ids in resample(len(counts)):
        value=fraction(sum(sums[i] for i in ids),sum(counts[i] for i in ids))
        draws.append(math.inf if value is None else value)
    draws.sort()
    bounds=[draws[math.ceil(q*len(draws))-1] for q in (.025,.975)]
    return dict(value=fraction(sum(sums),sum(counts)),
                percentiles=[None if math.isinf(x) else x for x in bounds],
                undefined_draws=draws.count(math.inf))


def summarize(group,assigned):
    h=histories(group,assigned)
    tasks={i:outcomes(histories(group,[i])) for i in assigned}
    full=outcomes(h)
    n=len(group)
    attempts=[a for d in h for a in d]
    correct=[outcomes(histories([r],assigned))["final"] for r in group]
    full.update(authors=n,assigned=len(h),first_rate=fraction(full["first"],len(h)),
                final_rate=estimate(correct,[len(assigned)]*n),
                compile_failures=sum(not a["compiled"] for a in attempts),
                public_failures_after_compile=sum(a["compiled"] and not a["public"] for a in attempts),
                hidden_failures_after_public=sum(a["public"] and not a["hidden"] for a in attempts),
                compiled_median_ms=mid(a["ms"] for a in attempts if a["compiled"]),
                tasks=tasks)
    return full


def costs(group,tokens,assigned):
    def charge(r):
        drafts=[a for d in histories([r],assigned) for a in d]
        return (tokens[r["packet"]],sum(tokens[a["source"]] for a in drafts),
                sum(tokens[a["feedback"]] for a in drafts))
    charges=[charge(r) for r in group]
    packet,source,feedback=map(sum,zip(*charges))
    totals=list(map(sum,charges))
    correct=[outcomes(histories([r],assigned))["final"] for r in group]
    final={i:sum(tokens[d[-1]["source"]] for d in histories(group,[i]) if d) for i in assigned}
    return dict(packet=packet,source_all=source,feedback=feedback,proxy=sum(totals),
                source_final=sum(final.values()),source_final_by_task=final,
                per_correct=estimate(totals,correct),
                drafts_and_feedback_per_correct=estimate([s+f for _,s,f in charges],correct))


def report(rows):
    validate(rows)
    groups={m:[r for r in rows if r["mode"]==m] for m in MODES}
    groups={m:g for m,g in groups.items() if g}
    assigned={m:OLD if m=="old" else TASKS for m in groups}
    if "old" in groups and "plain" in groups:
        groups["plain_subset"]=groups["plain"]
        assigned["plain_subset"]=OLD
    result=dict(
        method="Packet once per author plus each full draft and feedback separately. No reasoning, cache or tool telemetry. Source_final includes incorrect final drafts.",
        scoring="First and final count fully correct submissions. Missing tasks fail both. Failed counts all unsuccessful drafts. Median ms covers all attempts. First correct elapsed ms is the median across tasks solved at least once, cumulative from each author's start.",
        uncertainty="Resample whole authors within a mode with replacement, keeping their tasks together. Nearest-rank 2.5/97.5 percentiles over n^n draws for n<=5, else 10000 seeded draws. Null cost means no successes and ranks above finite costs. Severe limits with three contexts per mode and fixed tasks.",
        ratios="Peer proxy per correct divided by mode proxy per correct. Values above one favor the mode. Compare success rates separately.",
        historical="Old and plain_subset cover tasks 1–5, 7, 8. Packet costs differ because plain authors also saw three more tasks. Compare drafts plus feedback separately.",
        outcomes={m:summarize(g,assigned[m]) for m,g in groups.items()},tokens={})
    for name,tokens in count_text(rows).items():
        scores={m:costs(g,tokens,assigned[m]) for m,g in groups.items()}
        for mode,s in scores.items():
            if assigned[mode]==OLD: continue
            ratios=s["peer_over_mode"]={}
            solved=result["outcomes"][mode]["final"]
            for peer in ("rust","go"):
                if peer in scores and peer!=mode:
                    ratios[peer]=fraction(scores[peer]["proxy"]*solved,
                                          s["proxy"]*result["outcomes"][peer]["final"]) if solved else None
        result["tokens"][name]=scores
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers",type=Path,nargs="?",default=HERE/"answers.json")
    parser.add_argument("--check",type=Path,help="Fail on drift from a stored metrics report.")
    args=parser.parse_args()
    saved=report(json.loads(args.answers.read_text(encoding="utf-8")))
    if args.check and json.loads(args.check.read_text(encoding="utf-8"))!=saved:
        raise SystemExit("Metrics differ from saved report")
    print(json.dumps(saved,indent=2,allow_nan=False))
