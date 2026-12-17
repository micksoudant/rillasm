"""Supplemental assembly equality across independently authored callers."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from trial import HERE, TARGETS, files, sha


def run(package):
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        files(d)
        for key,events in json.loads((HERE/"answers.json").read_bytes()).items():
            (d/"main.rill").write_text(events[-1]["source"])
            for target in TARGETS:
                asm=sp.check_output([package/"rill","asm",".","--target",target],cwd=d)
                if report.setdefault(target,sha(asm))!=sha(asm):
                    raise ValueError((key,target))
    return report


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
