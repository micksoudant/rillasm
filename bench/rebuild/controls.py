"""Known-good native and emulated runs, with deliberate faults that scoring must detect."""
from pathlib import Path
import json
import sys
import tempfile
import oracle
import screen
from verify import HERE,EXPECTED,score,public

def controls(compiler):
    src=(HERE.parents[1]/"apps/skylark.rill").read_text()
    reference=score(src,compiler)
    if not reference["passed"]: raise ValueError(reference)
    bad={}
    for name,old,new,i in [("pause","if pressed&4","if False",0),
                           ("lower","d >= -23","d > -23",2),("upper","d <= 23","d < 23",3)]:
        script=list(oracle.scripts())[i]
        got=screen.play(src.replace(old,new),"x86-64",compiler,script)
        if got["sha256"]==EXPECTED["runs"][i]["sha256"]: raise ValueError(name)
        bad[name]=got
    for name,s in (("pixel",src.replace("    sky(bg)","    sky(bg)\n    bg[0]+=1")),
                   ("compiler",src.replace("    sky(bg)","    sky(unknown)"))):
        with tempfile.TemporaryDirectory() as tmp:
            row=public(s,compiler,Path(tmp))
            if row["public"] or (row["compiled"]!=(name=="pixel")): raise ValueError(name)
            bad[name]=row["feedback"]
    return dict(reference=reference,negative=bad)

if __name__=="__main__":
    print(json.dumps(controls(Path(sys.argv[1]).resolve()),indent=2))
