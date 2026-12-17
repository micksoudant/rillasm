"""Restage the prior game protocol outside the repo with only documentation changes."""
from pathlib import Path
import json
import subprocess as sp
import sys

HERE=Path(__file__).resolve().parent

def stage(d):
    d.mkdir(parents=True)
    data=sp.check_output(["git","archive","7b1d33e","bench/rebuild","bench/sky/states.py",
                          "bench/portfolio.py","bench/jpeg/rss.c","apps/skylark.rill"],cwd=HERE.parents[1])
    sp.run(["tar","-xf","-","-C",d],input=data,check=True)
    package=d/"package"
    package.mkdir()
    data=sp.check_output(["git","archive","eb2777f","rill","skills/rillasm"],cwd=HERE.parents[1])
    sp.run(["tar","-xf","-","-C",package],input=data,check=True)
    skill=package/"skills/rillasm"
    (skill/"SKILL.md").write_bytes((HERE/"entry.md").read_bytes())
    (skill/"references/graphics.md").write_bytes((HERE/"graphics.md").read_bytes())
    trial=d/"bench/rebuild"
    menu=trial/"instructions.txt"
    menu.write_text(menu.read_text().replace("Use ./ref apps","Use ./ref graphics, ./ref apps"))
    study=trial/"study.py"
    study.write_text(study.read_text().replace('revision="eb2777f"','revision="eb2777f+guide"')
                     .replace('("ref apps","ref contract"','("ref graphics","ref apps","ref contract"'))
    frozen=sp.check_output(["python3","-B",study,package,"freeze"])
    prior=json.loads((trial/"freeze.json").read_text())
    current=json.loads(frozen)
    for section,changes in [("tools",set()),("protocol",{"instructions.txt","study.py"}),
                            ("package",{"skills/rillasm/SKILL.md","skills/rillasm/references/graphics.md"})]:
        a,b=prior[section],current[section]
        if {k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}!=changes:
            raise ValueError(section)
    (trial/"freeze.json").write_bytes(frozen)
    sys.stdout.buffer.write(frozen)

if __name__=="__main__":
    stage(Path(sys.argv[1]).resolve())
