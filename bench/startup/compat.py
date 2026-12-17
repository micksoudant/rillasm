"""Check the current applications and examples with two compiler trees."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import sys

root=Path(__file__).resolve().parents[2]
before=Path(sys.argv[1]).resolve()
report={}
for pattern in ("apps/*.rill","examples/*.rill","examples/projects/*.rill","examples/projects/*/main.rill"):
    for src in sorted(root.glob(pattern)):
        targets=["x86-64","dispatch","aarch64"]
        if src.stem=="skylark": targets.remove("aarch64")
        if src.stem=="kernels": targets.append("avx2")
        for target in targets:
            args=["asm",src,"--target",target]
            a,b=(sp.check_output([base/"rill",*args]) for base in (before,root))
            tag=f"{src.relative_to(root)}/{target}"
            if a!=b: raise ValueError(f"{tag}: assembly changed")
            report[tag]=hashlib.sha256(a).hexdigest()
print(json.dumps(report,indent=2))
