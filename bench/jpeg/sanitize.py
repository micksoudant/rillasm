"""Run the same valid corpus through instrumented C lowering on the native host."""
from pathlib import Path
import subprocess as sp
import tempfile
from check import corpus, ref, repo

with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/"check"
    code=sp.check_output([repo/"rill","c",repo/"apps/gray.rill","--target","x86-64"])
    sp.run(["gcc","-O2","-ffp-contract=off","-fsanitize=address,undefined","-fno-sanitize-recover=all",
            "-no-pie","-x","c","-","-o",exe],input=code,check=True)
    for count,(label,data) in enumerate(corpus(),1):
        p=sp.run([exe],input=data,capture_output=True,timeout=10)
        if p.returncode or p.stderr or p.stdout!=sp.check_output(ref,input=data):
            raise ValueError((label,p.returncode,p.stderr))
    print("Sanitized images",count)
