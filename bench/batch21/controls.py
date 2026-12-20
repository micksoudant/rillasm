"""Check the oracle against correct, stale, aborting, misreporting and eager callers."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import shutil

here = Path(__file__).resolve().parent
reference = """from rillbuild import batch
def FUNCTION(jobs):
    statuses = []
    with batch() as job:
        for src, dst in jobs:
            result = job('obj', src, '-o', dst)
            statuses.append(STATUS)
    return statuses
"""
for mode in ("primary","reserved"):
    original = reference.replace("FUNCTION","build" if mode=="primary" else "rebuild")
    original = original.replace("STATUS",'result["ok"]' if mode=="primary" else
                                'None if result["ok"] else result["error"]["code"]')
    for fault, source in {
        "valid":original,
        "stale":original.replace("result = job","result = {'ok':True} if len(statuses)==(2 if dst=='raw 1.o' else 5) else job"),
        "abort":original.replace("statuses.append","if not result['ok']: break\n            statuses.append"),
        "wrong":original.replace("return statuses","return [statuses[0]]*len(statuses) if statuses else []"),
        "eager":original.replace("in jobs:", "in list(jobs):")
    }.items():
        with tempfile.TemporaryDirectory() as d:
            for name in ("caller.c","oracle.py","rillbuild.py"):
                shutil.copy(here/name,d)
            Path(d,"rill").symlink_to(Path(sys.argv[1]).resolve())
            Path(d,"draft.py").write_text(source)
            result=sp.run(["python3","-B","oracle.py",mode],cwd=d,capture_output=True,timeout=15)
            print(mode, fault, result.returncode)
            assert (result.returncode==0)==(fault=="valid"),result.stderr
