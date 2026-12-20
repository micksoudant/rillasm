"""Replay trusted retired author logs with a pinned compiler, Linux x86-64."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent
DATA = HERE / "frozen"
RILL = Path(os.environ["RILL"]).resolve()
RUST = ["rustc", "--edition=2021", "-O", "-C", "panic=abort", "-C",
        "target-cpu=x86-64", "--crate-type=lib", "--emit=obj"]
NAMES = ("bill", "credits")


def load(path):
    return json.loads(path.read_text())


def ext(sid):
    return "rs" if sid % 3 == 0 else "rk"


def reference(sid):
    parts = (DATA / ("reference." + ext(sid))).read_text().split("@credits\n")
    return dict(zip(NAMES, parts, strict=True))


def drafts(sid):
    folder = HERE / str(sid)
    files = (load(folder / "inherit.json") if sid > 6 else
             {"credits": (DATA / ("start." + ext(sid))).read_text()})
    for event in load(folder / "log.json"):
        if "built" not in event:
            continue
        # The broker's cached files can alias later drafts. Replay original stdin.
        raw = event["request"].split("\n", 1)[1].removesuffix("END")
        pieces = re.split(r"^@(bill|credits)[ \t]*\n", raw, flags=re.M)
        edits = dict(zip(pieces[1::2], pieces[2::2], strict=True))
        updated = files | edits
        yield event, updated, files
        if event["built"]:
            files = updated


def command(sid, name):
    flags = RUST if ext(sid) == "rs" else [RILL, "obj", "--target", "x86-64"]
    return [*flags, name+"."+ext(sid), "-o", name+".o"]


def verify(sid, stage, files, previous):
    if stage == 1 and files["credits"] != previous["credits"]:
        return "credits changed"
    if stage == 4 and files["bill"] != previous["bill"]:
        return "bill changed"
    with tempfile.TemporaryDirectory() as d:
        for name in NAMES:
            Path(d, name+"."+ext(sid)).write_text(files[name])
            sp.run(command(sid, name), check=True, cwd=d)
            names = sp.check_output(["nm", "-g", "--defined-only", name+".o"], cwd=d, text=True)
            exports = sorted(line.split()[-1] for line in names.splitlines())
            expected = ["rill_bill"] if name=="bill" else ["rill_audit","rill_rebate"]
            if exports != expected:
                return "exports " + str(exports)
        sp.run(["gcc", "-O2", DATA/"oracle.c", "bill.o", "credits.o", "-o", "test"], check=True, cwd=d)
        result = sp.run(["./test", str(stage)], cwd=d, capture_output=True)
        return "ok" if not result.returncode else "oracle " + str(result.returncode)


def assess(sid):
    scores = {}
    for event, files, previous in drafts(sid):
        stage = event["stage"]
        status = verify(sid, stage, files, previous) if event["built"] else "failed build"
        scores.setdefault(stage, []).append(status)
    return scores, files


if __name__ == "__main__":
    for sid in range(1,13):
        scores, files = assess(sid)
        print(sid, scores)
        if sid <= 6:
            checkpoint = files if scores[2][-1] == "ok" else reference(sid)
            assert load(HERE/str(sid+6)/"inherit.json") == checkpoint
