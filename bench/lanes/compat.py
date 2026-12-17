"""Recheck application and example assembly against a compiler tree before the lane experiment."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys
root=Path(__file__).resolve().parents[2]
before=Path(sys.argv[1]).resolve()
report={}
for folder in ("apps","examples","examples/projects"):
    for src in sorted((root/folder).glob("*.rill")):
        for target in ("x86-64","dispatch","aarch64"):
            if src.stem=="skylark" and target=="aarch64": continue
            def asm(base):
                fixture=root/"bench/jpeg/baseline.rill" if src==root/"apps/gray.rill" else src
                if src==root/"apps/skylark.rill": fixture=root/"bench/sky/baseline.rill"
                if src==root/"apps/weather.rill": fixture=root/"bench/stations/baseline.rill"
                if src==root/"examples/projects/weather.rill": fixture=root/"bench/stations/records.rill"
                return sp.check_output([base/"rill","asm",fixture,"--target",target])
            a,b=asm(before),asm(root)
            tag=str(src.relative_to(root))+"/"+target
            if a!=b: raise ValueError(f"{tag}: assembly changed")
            report[tag]=hashlib.sha256(a).hexdigest()
print(json.dumps(report,indent=2))
