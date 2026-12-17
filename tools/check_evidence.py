"""Audit saved evidence after a campaign. No compilation, network, or Git required."""
import hashlib
import json
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[1]
BENCH=ROOT/"bench"


def read(name):
    return json.loads((BENCH/(name+".json")).read_text())


def require(ok,what):
    if not ok:
        raise ValueError(f"Evidence check failed for {what}")


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify():
    sources=read("ledger")["apps"]
    jpeg=read("jpeg/tokens")
    require(sources["gray"]["current"]["sha256"]==digest(BENCH/"jpeg/baseline.rill")==jpeg["old"]["sha256"],"gray baseline")
    timing=read("jpeg/timing")
    for stage,h in timing["sources"].items():
        require(h==jpeg[stage]["sha256"],"gray "+stage)
        require(median(timing["build_ms"][stage])==timing["median_build_ms"][stage],"gray build "+stage)
    require(jpeg["peek_old"]["assembly"]==jpeg["peek_endian"]["assembly"],"gray lookahead")
    historical={r["name"][5:]:(r["input"],r["output"]) for r in read("more")["results"] if r["name"].startswith("gray/")}
    actual={r["name"]:(r["input"],r["output"]) for r in timing["results"]}
    require(len(historical)==6 and historical.items()<=actual.items(),"gray paired images")
    for folder in ("apps","examples"):
        for path in (ROOT/folder).glob("*.rill"):
            if folder=="examples" and path.stem not in sources: continue
            expected=jpeg["current"] if folder=="apps" and path.stem=="gray" else sources[path.stem]["current"]
            require(expected["sha256"]==digest(path),path.name)
    trials=read("blind/results")
    for tag in "abc":
        for rev,row in trials["checks"][tag].items():
            require(row["sha256"]==digest(BENCH/"blind"/tag/(rev+".rill")),tag+"/"+rev)
            require(row["total"]==111 and row["passed"]+len(row["failures"])==111,tag+"/"+rev)
    for name in ["jpeg/timing","current","before-more","batched","more","million","billion","million-current","billion-current",
                 "race-first","race","peers","matched","blind/results"]:
        report=read(name)
        for row in [*report["results"],*report.get("builds",{}).values()]:
            for key,vals in row["samples_ms"].items():
                require(min(vals)>0 and median(vals)==row["median_ms"][key],(name,key))
                if "mad_ms" in row:
                    require(median(abs(x-median(vals)) for x in vals)==row["mad_ms"][key],(name,key,"MAD"))
        for key,row in report.get("clean_build_ms",{}).items():
            require(all(len(v)==5 and median(v)==row["median"][k] for k,v in row["samples"].items()),(name,key))
        if "kernels" in report:
            for row in report["kernels"]["results"]:
                for k,samples in row["samples_ns"].items():
                    require(abs(median(samples)-row["ns"][k])<1e-5,(name,row["kernel"],k))
    for before,after in [("portfolio","current"),("before-more","batched"),("batched","more"),
                         ("race-first","race"),("peers","matched")]:
        orig={r["name"]:(r["input"],r["output"]) for r in read(before)["results"]}
        for row in read(after)["results"]:
            require(orig[row["name"]]==(row["input"],row["output"]),(before,after,row["name"]))
    require(read("race-first")["game"]["replay_sha256"]==read("race")["game"]["replay_sha256"],"replay")
    print("Verified current sources, blind submissions, medians, dispersion and paired fixture hashes.")


if __name__=="__main__":
    verify()
