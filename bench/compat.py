"""Differential checks against coreutils 9.12, plus optional memory instrumentation."""
import argparse
import base64
import itertools
import os
from pathlib import Path
import random
import subprocess as sp
import tempfile

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--sanitize",action="store_true")
args=parser.parse_args()
rng=random.Random(789)
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/"rill64"
    src=root/"apps/base64.rill"
    sp.run([root/"rill","build",src,"--target","dispatch","-o",exe],check=True)
    samples=[bytes(combo) for n in range(1,5) for combo in itertools.product(b"BA=\n!",repeat=n)]
    for _ in range(400):
        b=bytearray(base64.b64encode(rng.randbytes(rng.randrange(200))))
        for i in range(4):
            b.insert(rng.randrange(len(b)+1),rng.choice(b"!\r\n\xff\0="))
        samples.append(bytes(b))
    def run(app,flag,b):
        p=sp.run([app,flag],input=b,capture_output=True,timeout=5)
        return p.returncode,p.stdout
    for flag in ("-d","-di"):
        for b in samples:
            if run("/usr/bin/base64",flag,b)!=run(exe,flag,b):
                raise RuntimeError((flag,b))
    print("Matched GNU stdout and exit status on",2*len(samples),"decode cases")
    if args.sanitize:
        for target in ["portable","dispatch"]:
            c=sp.check_output([root/"rill","c",src,"--target",target])
            sp.run(["gcc","-O2","-fsanitize=address,undefined","-fno-sanitize-recover=all",
                    "-fno-omit-frame-pointer","-x","c","-","-o",exe],input=c,check=True)
            env={**os.environ,"ASAN_OPTIONS":"detect_leaks=0:halt_on_error=1"}
            for n in (0,1,2,63,64,65,76,77,58367,58368,58369,117000):
                data=rng.randbytes(n)
                for wrap in ("-w0","-w1","-w76","-w83"):
                    r=sp.check_output([exe,wrap],input=data,env=env)
                    if sp.check_output([exe,"-d"],input=r,env=env)!=data:
                        raise RuntimeError((target,n,wrap))
            print(target,"passed 48 ASan/UBSan round trips. Leak checks disabled.")
