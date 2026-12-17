"""Use the frozen teaching cards with the checkout's current parsers."""
import json
from pathlib import Path
import study

folder=Path(__file__).resolve().parent
study.SKILLS["compact"]=folder/"compact.md"
locked=json.loads((folder/"freeze.json").read_bytes())
for name,source in study.SKILLS.items():
    key="skills/rill-k/SKILL.md" if name=="compact" else "bench/teaching/ordinary.md"
    if study.digest(source.read_text())!=locked["files"][key]:
        raise ValueError(key)
for k,item in study.SLOTS.items():
    if study.digest("".join(study.card(item).values()))!=locked["cards"][k]:
        raise ValueError(k)
# "context" contains unrelated reference documents that evolve with the checkout.
for enc,measured in study.teaching().items():
    for mode in study.MODES:
        if measured[mode]!=locked["tokens"][enc][mode]:
            raise ValueError((enc,mode,"instruction costs"))
if study.metrics()!=json.loads((folder/"metrics.json").read_bytes()):
    raise ValueError("cost per correct")
study.collect()
print("Replayed all teaching attempts and token counts.")
