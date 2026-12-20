"""Cross verified recipient objects and measure only the linked stage-four batch."""
from itertools import product
import json
import os
import subprocess as sp
import tempfile
from pathlib import Path
from measure import build, digest, stats, write
from replay import DATA, HERE, NAMES, assess, load


def main():
    report = dict(affinity=sorted(os.sched_getaffinity(0)), rounds=[], results={})
    expected = load(HERE/"native.json")["results"]
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        for sid in (7,8):
            scores, files = assess(sid)
            assert scores[4]==["ok"]
            write(folder,sid,files)
            build(sid,folder,NAMES)
            for i,name in enumerate(NAMES):
                obj = folder/(name+".o")
                assert digest(obj)==expected[str(sid)]["sha256"][i]
                obj.rename(folder/f"{name}{sid}.o")
        for a,b in product((7,8),repeat=2):
            key = f"{a}{b}"
            sp.run(["gcc","-O2",DATA/"oracle.c",f"bill{a}.o",f"credits{b}.o","-o",key],
                   cwd=d,check=True)
            report["results"][key] = dict(batch_ms=[])
        keys = list(report["results"])
        for i in range(-1,16):
            pivot = (i//2)%len(keys)
            order = keys[pivot:]+keys[:pivot]
            if i%2:
                order.reverse()
            report["rounds"].append(order)
            for key in order:
                ns, checksum = sp.check_output(["./"+key,"4"],cwd=d,text=True).split()
                assert checksum == expected["7"]["samples"][0]["checksum"]
                if i>=0:
                    report["results"][key]["batch_ms"].append(int(ns)/1e6)
        for row in report["results"].values():
            row["median_mad"] = stats(row["batch_ms"])
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
