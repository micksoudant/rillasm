"""Sample the unmodified baseline decoder before tuning. Linux x86-64."""
import collections
import json
from pathlib import Path
import random
import subprocess as sp
import tempfile

here = Path(__file__).resolve().parent
repo = here.parents[1]
ref = "djpeg -strict -grayscale -dct int -pnm".split()


def jpeg(w, h, raw, quality, args=()):
    pgm = f"P5\n{w} {h}\n255\n".encode() + raw
    return sp.check_output(["cjpeg", "-grayscale", "-quality", str(quality), *args], input=pgm)


def baseline(d):
    data = sp.check_output(["git", "archive", "ed79f14", "apps/gray.rill", "rill", "skills/rillasm"], cwd=repo)
    sp.run(["tar", "-xf", "-", "-C", d], input=data, check=True)


def profile(d):
    baseline(d)
    source = sp.check_output([d/"rill", "c", d/"apps/gray.rill", "--target", "x86-64"], text=True)
    (d/"scan.c").write_text(source)
    sp.run(["gcc", "-O3", "-std=c11", "-ffp-contract=off", "-fno-semantic-interposition",
            "-fno-asynchronous-unwind-tables", "-march=x86-64", "-ffunction-sections",
            "-fdata-sections", "-Wl,--gc-sections", "-g", "-no-pie", "scan.c", here/"sample.c",
            "-o", "scan"], cwd=d, check=True)
    results = {}
    for kind, raw in (("texture", random.Random(4803).randbytes(2048**2)), ("flat", bytes([128])*2048**2)):
        data = jpeg(2048, 2048, raw, 90)
        expected = sp.check_output(ref, input=data)
        pcs = []
        (d/"in").write_bytes(data)
        for _ in range(40):
            with (d/"in").open("rb") as src, (d/"out").open("wb") as dst:
                p = sp.run([d/"scan"], stdin=src, stdout=dst, stderr=sp.PIPE, check=True)
            if (d/"out").read_bytes() != expected:
                raise ValueError("profile output mismatch")
            pcs.extend(p.stderr.decode().split())
        if not pcs:
            raise ValueError("no samples")
        rows = sp.check_output(["addr2line", "-f", "-e", d/"scan"], input="\n".join(pcs)+"\n", text=True).splitlines()
        hits = collections.Counter()
        for func, loc in zip(rows[::2], rows[1::2]):
            line = loc.split(":")[-1].split()[0]
            text = source.splitlines()[int(line)-1].strip() if line.isdigit() and "scan.c:" in loc else ""
            hits[(func, line, text)] += 1
        results[kind] = dict(samples=len(pcs), functions=collections.Counter(rows[::2]),
                             top=[dict(function=f, line=l, code=t, hits=n) for (f,l,t),n in hits.most_common(16)])
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(profile(Path(tmp)), indent=2))
