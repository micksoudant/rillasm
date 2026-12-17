"""Verify both measurement sets and the final compiler source digests."""
import json
import subprocess as sp
from statistics import median
from measure import BASE, NAMES, ROOT, SEED, digest


def verify(path):
    report=json.loads(path.read_text())
    assert report["baseline"]==BASE and report["order_seed"]==SEED
    assert set(report["work"])=={"build","build8","check","check32","run"}
    assert set(report["prepare"])=={"prepared","ready"}
    assert len(report["programs"])==9
    for work in report["work"].values():
        assert set(work)==set(NAMES)
    for count,group in [(9,report["prepare"]),*((15,g) for g in report["work"].values())]:
        for row in group.values():
            xs=row["samples_ms"]
            assert len(xs)==count and min(xs)>0
            m=median(xs)
            assert m==row["median_ms"] and median(abs(x-m) for x in xs)==row["mad_ms"]
    return report


if __name__=="__main__":
    first,repeat=(verify(ROOT/"bench/startup2"/name) for name in ("result.json","repeat.json"))
    assert first["programs"]==repeat["programs"]
    rev="ac549d50b5a2da4fcafabee2c82579673527188f"
    names=sp.check_output(["git","ls-tree","-r","--name-only",rev,"rill","compiler"],
                          cwd=ROOT,text=True).splitlines()
    assert repeat["sources"]=={f:digest(sp.check_output(["git","show",rev+":"+f],cwd=ROOT)) for f in names}
    print("Both startup trials, common executable hashes and archived compiler sources verified.")
