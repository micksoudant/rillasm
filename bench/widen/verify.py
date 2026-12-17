"""Recompute saved statistics and verify the benchmark sources and seeded counts."""
import json
import random
import subprocess as sp
from measure import HERE, ROOT, FILES, SIZES, DATA_SEED, digest, stats, tokens


BEFORE = "369e6467e8e686cbbe11260b775117c7ca5ac2e0"


def verify(report, revision):
    def source(path):
        if revision is None:
            return (ROOT/path).read_bytes()
        return sp.check_output(["git","show",revision+":"+str(path)],cwd=ROOT)


    for path,sha in report["sources"].items():
        if digest(source(path))!=sha:
            raise ValueError(f"Changed file {path}")
    if tokens({k:source(p.relative_to(ROOT)).decode() for k,p in FILES.items()})!=report["tokens"]:
        raise ValueError("Token count mismatch")
    if report["data_seed"]!=DATA_SEED:
        raise ValueError("Unexpected seed")

    def check(rows,n):
        if rows.keys()!=FILES.keys():
            raise ValueError("Missing or unexpected programs")
        for key,row in rows.items():
            samples=row["samples"]
            if len(samples)!=n or min(samples)<=0 or stats(samples)!=row:
                raise ValueError((key,n))

    check(report["build_ms"],9)
    data = random.Random(DATA_SEED).randbytes(max(SIZES))
    for n in SIZES:
        run = report["run_ms"][str(n)]
        if digest(data[:n])!=run["input"] or f"{sum(x>127 for x in data[:n])}\n"!=run["expected"]:
            raise ValueError((n,"bad input or output"))
        check(run["timings"],15)


if __name__=="__main__":
    for name,revision in (("result",BEFORE),("repeat",BEFORE),("shift","ecdd144d8a1227a1bd74e6c931a68fea5ac8f06d")):
        verify(json.loads((HERE/(name+".json")).read_text()),revision)
        print(name,"saved samples, digests, tokens and counts verified")
