"""Recompute the trace answers, emitted code and timing statistics."""
from itertools import permutations
import json
from pathlib import Path
import tempfile

from measure import ARMS, FILES, HERE, REV, ROOT, SOURCE, assemble, digest, stats, tokens, trace


def check_rows(rows,count):
    assert set(rows)==set(ARMS)
    for row in rows.values():
        xs=row["samples"]
        assert len(xs)==count and min(xs)>0 and row==stats(xs)


def verify(d):
    data=json.loads((HERE/"result.json").read_text())
    assert data["control"]==REV
    assert data["sources"]=={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in FILES}
    assert data["tokens"]==tokens({"tides":SOURCE.read_text()})
    assert data["trace"]==trace(d)
    assert data["code"]==assemble(d)
    check_rows(data["emit_ms"],9)
    assert set(data["ns"])=={",".join(order) for order in permutations(ARMS)}
    cases=["trace","1","2","3","4","7","32","257","4096","65536"]
    for row in data["ns"].values():
        assert set(row)=={"sail","damage"}
        for series in row.values():
            assert set(series)==set(cases)
            for timing in series.values():
                check_rows(timing,12)
    for fn in ("sail","damage"):
        for n in cases:
            values={k:[trial[fn][n][k]["median"] for trial in data["ns"].values()] for k in ARMS}
            summary=[stats(xs) for xs in values.values()]
            wins=sum(y<x for x,y in zip(values["alpha"],values["new"]))
            print(fn,n,*(f"{v['median']:.3f} ± {v['mad']:.3f}" for v in summary),f"{wins}/6")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp).resolve())
