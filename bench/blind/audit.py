"""Verify frozen inputs, then separately probe carry propagation on all distinct builds."""
from evaluate import *

old=Path(sys.argv[1]).resolve()
locked=json.loads((base/"freeze.json").read_text())
for name,digest in locked.items():
    if name in ("a","b","c"):
        actual=fingerprint((old if name=="a" else ROOT)/"skills/rillasm")
    else:
        actual=sha((base/name).read_bytes())
    if actual!=digest: raise ValueError(f"{name} changed since trial, use frozen commits")
saved=json.loads((base/"results.json").read_text())
checks=[]
for n in (63,64,65,127,128,129,191,192,193,262143,262144,262145):
    for suffix in [b"",b"\n",b"\nx\n",b"\naaa\nxx"]:
        data=b"x"*n+suffix
        checks.append((data,str(sum(b"x" in x for x in data.split(b"\n"))).encode()+b"\n"))
report={}
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/"trial"
    for name in ("a","b","c"):
        root=old if name=="a" else ROOT
        rows=report[name]={}
        for src in sorted((base/name).glob("*.rill")):
            digest=sha(src.read_bytes())
            if src.stem in ("first","solution") and digest!=saved["checks"][name][src.stem]["sha256"]:
                raise ValueError(src)
            if digest in rows:
                rows[digest]["files"].append(src.name)
                continue
            sp.run([root/"rill","build",src,"-o",exe],check=True)
            failed=[]
            for i,(data,out) in enumerate(checks):
                p=sp.run([exe,"x"],input=data,capture_output=True,timeout=5)
                if (p.returncode,p.stdout)!=(0,out): failed.append(i)
            rows[digest]=dict(files=[src.name],failed=failed,total=len(checks))
print(json.dumps(report,indent=2))
