"""Public alpha 5 vs checkout probes. Pass the previous rill executable as argv[1]."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

old = Path(sys.argv[1]).resolve()
new = Path(__file__).resolve().parents[2]/"rill"
result = {}
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    cases = {
        "unknown": "pub main():i32{"+''.join(f'z{n}=1;' for n in range(500))+"}",
        "token": 'pub main():i32=0;\n"'+'ab'*50000+'"',
        "arity": 'f(i32 x){}\npub main():i32{'+'f();'*500+'return 0;}',
    }
    for case,src in cases.items():
        (root/"scratch.ra").write_text(src)
        sizes = []
        for rill in (old,new):
            p = sp.run([rill,"app","scratch.ra","--json"],cwd=root,capture_output=True,timeout=30)
            assert p.returncode==1 and json.loads(p.stderr)["error"]["file"]=="scratch.ra"
            sizes.append(len(p.stderr))
        result[case+"_stderr_bytes"] = sizes
    data = root/"data"
    data.write_bytes(bytes(range(256))*65536)
    expected = sum(i*i for i in range(256))*65536
    for name,rill,src in (("old",old,"u64=x*x/1"),("new",new,"u64=x*x/1"),("plain",old,"u64=x*x")):
        sp.run([rill,"build","-","-o",name],input=src+"\n",text=True,cwd=root,check=True)
        binary = (root/name).read_bytes()
        result[name] = dict(size=len(binary),sha256=hashlib.sha256(binary).hexdigest(),ms=[])
    assert result["plain"]["sha256"]==result["new"]["sha256"]
    with data.open("rb") as f:
        for i in range(12):
            for name in (("old","new") if i%2==0 else ("new","old")):
                f.seek(0)
                start = time.perf_counter_ns()
                got = sp.check_output([root/name],stdin=f)
                elapsed = time.perf_counter_ns()-start
                assert int(got)==expected
                result[name]["ms"].append(round(elapsed/1e6,4))
print(json.dumps(result,indent=2))
