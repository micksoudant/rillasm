"""Verify both measurement sets and the final compiler source digests."""
import json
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
    sources=[ROOT/"rill",*(ROOT/"compiler").glob("*")]
    assert repeat["sources"]=={str(f.relative_to(ROOT)):digest(f.read_bytes()) for f in sources if f.is_file()}
    print("Both startup trials, common executable hashes and final compiler sources verified.")
