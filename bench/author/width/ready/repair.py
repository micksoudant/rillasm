"""Model a separate scripted per-line check and one syntax repair. No model calls."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import check as grader


def replay(d):
    archive=sp.check_output(["git","archive",grader.BASE,"rill","compiler"],cwd=grader.ROOT)
    sp.run(["tar","-xf","-","-C",d],input=archive,check=True)
    lines=json.loads((HERE/"answers.json").read_text())["2"][1].splitlines()
    def check(line):
        (d/"t.rk").write_text(grader.expand(line,"group"))
        p=sp.run(["./rill","check","t.rk"],cwd=d,text=True,capture_output=True)
        return p.returncode,p.stderr or p.stdout
    bad,diagnostic=check(lines[5])
    corrected="equal kt8/16=t==k"
    good,reply=check(corrected)
    if bad!=1 or good or reply!="ok\n":
        raise ValueError("unexpected reply")
    text=dict(command="./rill check t.rk",success=reply,error=diagnostic,retry=corrected)
    costs=grader.tokens(text)
    for row in costs.values():
        row["eight_checks"]=8*(row["command"]+row["success"])
        row["extra_failure"]=row["error"]+row["retry"]+row["command"]
    return dict(messages=text,tokens=costs)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(replay(Path(tmp).resolve()),indent=2))
