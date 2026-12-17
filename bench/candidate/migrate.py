"""Recheck each historical source using its own compiler and the candidate."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile

ROOT=Path(__file__).resolve().parents[2]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run(revision,folder):
    rev=sp.check_output(["git","rev-parse",revision],cwd=ROOT,text=True).strip()
    data=sp.check_output(["git","archive",rev,"rill","skills","apps","examples"],cwd=ROOT)
    sp.run(["tar","xf","-"],input=data,cwd=folder,check=True)
    old=folder/"rill"
    result={}
    for pattern in ("apps/*.rill","examples/*.rill","examples/projects/*.rill","examples/projects/*/main.rill"):
        for path in sorted(folder.glob(pattern)):
            name=path.relative_to(folder).as_posix()
            header=sp.check_output([old,"header",path])
            if header!=sp.check_output([ROOT/"rill","header",path]):
                raise ValueError((rev,name,"C API changed"))
            signatures=[]
            for cli in (old,ROOT/"rill"):
                record=json.loads(sp.check_output([cli,"check",path,"--json"]))
                if not record["ok"]:
                    raise ValueError((name,"check"))
                signatures.append({k:v["kernel"] for k,v in record["functions"].items()})
            if signatures[0]!=signatures[1]:
                raise ValueError((rev,name,"function kind"))
            result[name]=dict(source=sha(path.read_bytes()),header=sha(header),functions=len(signatures[1]))
    return dict(commit=rev,compiler=sp.check_output([old,"--version"],text=True).strip(),files=result)


if __name__=="__main__":
    report=dict(version=sp.check_output([ROOT/"rill","--version"],text=True).strip(),baselines=[])
    for ref in ("c52d113","232c2d0"):
        with tempfile.TemporaryDirectory() as tmp:
            report["baselines"].append(run(ref,Path(tmp)))
    print(json.dumps(report,indent=2))
