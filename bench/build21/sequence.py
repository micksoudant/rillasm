"""Charge a complete sequence of requests to clean processes or one live batch."""
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from time import perf_counter_ns

from run import MATCHED, PIN, fresh, verify

PHASES = ("clean", "unchanged", "edit", "broken", "repair")
MODES = ("single", "restart", "live", "rust")


class Batch:
    def __init__(self, tool):
        self.tool = tool
        self.process = None
        self.failed = False

    def request(self, args):
        if self.process is None:
            self.process = sp.Popen([self.tool,"batch"],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
        print(json.dumps(args),file=self.process.stdin,flush=True)
        reply = json.loads(self.process.stdout.readline())
        self.failed |= not reply["ok"]
        return reply["ok"]

    def close(self):
        if self.process is None:
            return
        self.process.stdin.close()
        self.process.stdout.close()
        status = self.process.wait(timeout=10)
        assert status==int(self.failed)
        self.process = None
        self.failed = False


def inputs(sid):
    from replay import drafts, ext
    sources = [files for event, files, _ in drafts(sid)]
    width = max(len(files["credits"]) for files in sources)
    for files in sources:
        files["credits"] = files["credits"].ljust(width)
    assert sources[0]["bill"] == sources[1]["bill"]
    assert sources[0]["credits"] != sources[1]["credits"]
    return sources, ext(sid)


def run_sequence(tool, sid, mode, snapshots):
    from replay import command
    from measure import objects
    sources, suffix = inputs(sid)
    for name in ("bill","credits"):
        Path(name+".o").unlink(missing_ok=True)
        Path(name+"."+suffix).write_text(sources[0][name])
    path = Path("credits."+suffix)
    stamp = path.stat().st_mtime_ns
    batch = Batch(tool)
    elapsed = {}
    try:
        for phase in PHASES:
            if phase in ("edit","broken","repair"):
                new = sources[1]["credits"]
                path.write_text(new if phase!="broken" else "@"+new[1:])
                os.utime(path,ns=(stamp,stamp))
                assert path.stat().st_mtime_ns==stamp
                assert path.stat().st_size==len(sources[0]["credits"])
            names = ("bill","credits") if phase=="clean" else ("credits",)
            # Do not let a previous successful file stand in for the new result.
            for name in names:
                Path(name+".o").unlink(missing_ok=True)
            start = perf_counter_ns()
            for name in names:
                args = command(sid,name)
                if mode in ("live","restart"):
                    success = batch.request(args[1:])
                else:
                    p = sp.run(args,capture_output=True,timeout=10)
                    success = p.returncode==0
                assert success == (phase!="broken")
            if mode=="restart" or phase=="repair":
                batch.close()
            elapsed[phase] = (perf_counter_ns()-start)/1e6
            if phase=="broken":
                assert not Path("credits.o").exists()
            else:
                stage = 3 if phase in ("clean","unchanged") else 4
                verify(Path.cwd(),stage,snapshots[stage])
                assert objects(Path.cwd())==snapshots[stage]
    finally:
        batch.close()
    elapsed["total"] = sum(elapsed.values())
    return elapsed


def main():
    report = dict(pin=PIN, affinity=sorted(os.sched_getaffinity(0)), rounds=[], samples={},
                  rust=sp.check_output(["rustc","-Vv"],text=True), hashes={})
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        tool = fresh(folder/"fresh")
        os.environ["RILL"]=str(tool)
        sys.path.insert(0,str(MATCHED))
        from replay import command, load
        from measure import objects, stats
        native = load(MATCHED/"native.json")["results"]
        initial = Path.cwd()
        try:
            os.chdir(folder)
            for sid in (7,8,9,12):
                sources, suffix = inputs(sid)
                ref = report["hashes"][sid] = {}
                for stage,files in enumerate(sources,3):
                    for name,source in files.items():
                        Path(name+"."+suffix).write_text(source)
                        Path(name+".o").unlink(missing_ok=True)
                        sp.run(command(sid,name),check=True)
                    ref[stage] = objects(folder)
                    verify(folder,stage,ref[stage])
                assert ref[4]==native[str(sid)]["sha256"]
                assert ref[3][1]!=ref[4][1]
            cells = [(s,m) for s in (7,8) for m in MODES[:-1]]+[(9,"rust"),(12,"rust")]
            for i in range(-1,8):
                pivot = 2*(i//2)
                order = cells[pivot:]+cells[:pivot]
                if i%2:
                    order.reverse()
                report["rounds"].append(order)
                for sid,mode in order:
                    row = run_sequence(tool,sid,mode,report["hashes"][sid])
                    if i>=0:
                        report["samples"].setdefault(f"{sid}_{mode}",[]).append(row)
        finally:
            os.chdir(initial)
    report["median_mad"] = {name:{k:stats([r[k] for r in rows]) for k in rows[0]}
                            for name,rows in report["samples"].items()}
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
