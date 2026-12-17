"""Audit two reconstructed distributions, their relocated installation and negative controls."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def report(revision,folder,baseline):
    rev=sp.check_output(["git","--no-replace-objects","rev-parse","--verify","--end-of-options",
                         revision+"^{commit}"],cwd=ROOT,text=True).strip()
    first,second,install=[json.loads((folder/(p+".json")).read_bytes())
                          for p in ("first","second","installation")]
    for name in ("a","b"):
        actual=json.loads(sp.check_output([sys.executable,"-B",ROOT/"tools/release.py",
                                           "verify",rev,folder/name]))
        require(actual==first==second,"reproduced tar")
    require(first["commit"]==rev==install["commit"],"commit")
    require(install["matrix"]==json.loads(baseline.read_bytes()),"installation matrix")
    require(install["cache"]==["miss","hit","miss"] and install["project_tests"]==3 and
            install["diagnostic"]=="E_ARITY" and install["symbol"]=="lines.add","repair")
    package=folder/"relocated package"/("rillasm-"+first["version"])
    manifest=json.loads((package/"MANIFEST.json").read_bytes())
    require(manifest["commit"]==rev and len(manifest["files"])==first["files"],"manifest")
    for f,h in manifest["files"].items():
        src="INSTALL.md" if f=="README.md" else f
        data=sp.check_output(["git","--no-replace-objects","show",rev+":"+src],cwd=ROOT)
        require(hashlib.sha256(data).hexdigest()==h and (package/f).read_bytes()==data,f)
    bad=[]
    for case in ("extra","changed","mode","missing"):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"bad"
            shutil.copytree(package,dest)
            if case=="extra":
                (dest/"note").touch()
            elif case=="changed":
                (dest/"examples/demo.rill").write_text("def main():return 7")
            elif case=="mode":
                (dest/"rill").chmod(0o644)
            else:
                (dest/"skills/rillasm/scripts/runtime.h").unlink()
            test=sp.run([sys.executable,"-E","-S","-B",dest/"tools/install_check.py"],
                        cwd=tmp,capture_output=True,timeout=15)
            message=b"rill mode" if case=="mode" else b"payload digest or membership mismatch"
            require(test.returncode==1 and b"ValueError: "+message in test.stderr,case)
            bad.append(case)
    return dict(first=first,second=second,installation=install,manifest=manifest,rejected=bad)


if __name__=="__main__":
    print(json.dumps(report(sys.argv[1],Path(sys.argv[2]).resolve(),Path(sys.argv[3])),indent=2))
