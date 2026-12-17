"""Re-time successful authors from both studies alongside the shipped application."""
import json
from pathlib import Path
import sys
import tempfile

base=Path(sys.argv[1]).resolve()
trial=base/"bench/rebuild"
sys.path.insert(0,str(trial))
from timing import measure

docs=Path(__file__).resolve().parent
answers,results={},{}
for group,where in [("prior",docs.parent/"rebuild"),("guide",docs)]:
    for dest,name in [(answers,"answers"),(results,"results")]:
        dest.update({group+"-"+k:v for k,v in json.loads((where/(name+".json")).read_text()).items()})
with tempfile.TemporaryDirectory() as tmp:
    print(json.dumps(measure(base/"package",answers,results,Path(tmp)),indent=2))
