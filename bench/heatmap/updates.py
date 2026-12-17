"""Compare the hand edit to plain draft 9. Keep original measured drafts frozen."""
import json
import subprocess as sp
import tempfile
from pathlib import Path
from study import check, expected, here, inputs, repo

baseline = json.loads((here / "answers.json").read_text())[9]
example = repo / "examples/projects/heatmap"
current = dict(mode="plain", main=(example / "main.rill").read_text(),
               view=(example / "view.rill").read_text())
if current["view"] != baseline["view"]:
    raise ValueError("renderer changed")
for arm in (False, True):
    target = "arm" if arm else "host"
    result = check(current, arm)
    if result != baseline[target]:
        raise ValueError((target, result, baseline[target]))
    print(target, result)

with tempfile.TemporaryDirectory() as temp:
    d = Path(temp)
    for name in ("main", "view"):
        (d / (name + ".rill")).write_text(baseline[name])
    for target in ("portable", "dispatch", "avx2", "native"):
        def asm(path):
            return sp.check_output([repo / "rill", "asm", path / "main.rill", "--target", target])
        if asm(d) != asm(example):
            raise ValueError((target, "assembly drift"))
        exe = d / "app"
        sp.run([repo / "rill", "build", example / "main.rill", "--target", target, "-o", exe], check=True)
        for i, data in enumerate(inputs()):
            if sp.check_output([exe], input=data, timeout=3) != expected(data):
                raise ValueError((target, i))
        print(target, "passed", i + 1)

js = """
const pair=JSON.parse(require('fs').readFileSync(0,'utf8'));
for(const name of ['o200k_base','cl100k_base']){
    const t=require('js-tiktoken').getEncoding(name);
    const n=s=>t.encode(s).length;
    console.log(name, pair.map(r=>({main:n(r.main),project:n(r.main)+n(r.view)})));
}
"""
sp.run(["node", "-e", js], input=json.dumps([baseline, current]), text=True, check=True)
