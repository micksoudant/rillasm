"""Static scenarios on completed CLI trials. Nothing here predicts author success."""
import json
from pathlib import Path
import subprocess as sp
import sys

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH/"transfer"))
from metrics import JS
from tasks import RULES

card = (BENCH/"transfer/card.md").read_text()
example = card.split("```rill\n")[1].split("```")[0]
tiny = example + "u8 bytes, u64 ints. Cast widths. write(b) raw. Never run as Python.\n"
sketch = ("RillASM. print(sum(stdin>9)) counts bytes above nine. write emits raw. "
          "split(b,d) splits, drops only final empty. runs(mask) yields true lengths. "
          "words16le ignores odd tail. adjacent pairs overlap. scan(op,b,reset=x) resets at x, includes x.\n")
programs = ["print(max(runs(stdin>=128),default=0))\n",
            "for r in split(stdin,255):print(max(runs(r>=128),default=0))\n",
            "print(sum(b>a for a,b in adjacent(words16le(stdin))))\n",
            "write(scan(max,stdin,reset=0))\n"]


def read(name):
    return json.loads((BENCH/"transfer"/(name+".json")).read_bytes())


def project():
    sp.run([BENCH.parent/"rill","check","-","-q"],input=example.encode(),check=True,stdout=sp.PIPE)
    texts = [card, tiny, "RillASM\n"+card+RULES, "RillASM\n"+tiny+RULES, sketch, sketch+RULES, *programs]
    counts = json.loads(sp.check_output(["node","-e",JS],input=json.dumps(texts).encode()))
    forms = read("forms")
    report = dict(tiny=tiny, sketch=sketch, hypothetical=programs)
    for enc, lengths in counts.items():
        full, small, before, after, guide, packet, *costs = lengths
        data = report[enc] = dict(card=full, tiny=small, sketch=guide, sketch_packet=packet, programs=costs)
        for model in ("astra","sol"):
            stats = read(model+"/metrics")[enc]
            groups = stats["groups"]
            if any(groups[k]["final"] != 12 for k in ("short","rust","go")):
                raise ValueError("Check denominators")
            budget = min(groups[k]["total"] for k in ("rust","go"))*7//10
            def parts(letter):
                rows = [v["parts"] for k,v in stats["authors"].items() if k.endswith(letter)]
                return {k:sum(r[k] for r in rows) for k in rows[0]}
            current, peer = parts("b"), parts("d")
            if current["packet"] != 3*before or peer["references"] or groups["short"]["attempts"] != 12:
                raise ValueError("Workflow changed")
            dense = sum(x["forms"]["ascii"][enc] for x in forms[model].values())
            if sum(x["forms"]["authored"][enc] for x in forms[model].values()) != current["payload"]:
                raise ValueError("Source differs from submitted payload")
            total = sum(current.values())
            other = total-current["payload"]
            parity = sum(peer.values())-peer["payload"]
            data[model] = dict(total=total, go=sum(peer.values()), rust=groups["rust"]["total"],
                target=budget, submitted=current["payload"], other=other, go_other=parity,
                submitted_budget_at_parity=budget-parity, extra_cut=current["payload"]+parity-budget,
                tiny_only=total+3*(after-before), ascii_only=other+dense,
                tiny_plus_ascii=other+dense+3*(after-before),
                optimistic_sketch=parity-peer["packet"]+3*(packet+sum(costs)))
    return report


if __name__ == "__main__":
    print(json.dumps(project(),indent=2))
