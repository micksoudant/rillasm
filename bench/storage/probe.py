"""Replay a guarded C caller against all u32 lowering routes on Linux x86-64 with AVX2."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
# Pass a compiler archive root to repeat the identical test against an earlier version.
ROOT = Path(sys.argv[1]).resolve() if __name__ == "__main__" and len(sys.argv) > 1 else HERE.parents[1]
if not (ROOT / "skills/rillasm/scripts/build.py").is_file():
    raise SystemExit("Expected a compiler tree with skills/rillasm/scripts")
sys.path.insert(0, str(ROOT / "skills/rillasm/scripts"))
import build
from language import parse

SOURCE = """def dot(a,b): return sum(a*b)
def mix(k:u32,a,o,b,c:u32): store(o,(a*k+b)^c)
def square(x:In[u32])->u32: return dot(x,x)
def spread(x:In[u32],gain:u32,y:Out[u32],bias:u32): mix(gain,x,y,x,bias)
"""


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def probe(directory):
    funcs = parse(SOURCE)
    header = build.header(funcs)
    (directory / "api.h").write_text(header)
    report = dict(source=digest(SOURCE), header=digest(header), caller=digest((HERE / "check.c").read_text()),
                  lengths=[0, 257], input_offsets_words=[0, 1, -1, 7, -7, 300], results={})
    routes = [(t, "gcc", 4) for t in ("x86-64", "portable", "aarch64", "avx2")]
    routes.extend(("avx2", "direct", u) for u in (1, 2, 4, 8))
    for target, backend, unroll in routes:
        tag = target + "-" + backend + (str(unroll) if backend == "direct" else "")
        cc, runner = build.compiler(target), build.runner(target)
        asm, lowering = build.assemble(funcs, backend, target, unroll)
        kernel = "avx2" if backend == "direct" else "gcc"
        if lowering != dict(dot=kernel, mix=kernel, square="gcc", spread="gcc"):
            raise ValueError((tag, lowering))
        code = directory / "program.s"
        exe = directory / "program"
        code.write_text(asm)
        sp.run([cc, "-std=c11", "-O2", "-fno-tree-vectorize", "-Wall", "-Wextra", "-Werror",
                *(["-static"] if runner else []), "-I", directory, HERE / "check.c", code, "-o", exe],
               check=True, timeout=30)
        calls = int(sp.check_output([*runner, exe], timeout=30))
        if calls != 258 * (6 + 1) * 2:
            raise ValueError((tag, calls))
        print(tag, calls, "C calls passed", file=sys.stderr)
        report["results"][tag] = dict(gcc=sp.check_output([cc, "-dumpfullversion"], text=True).strip(),
                                      runner=Path(runner[0]).name if runner else "native",
                                      routes=lowering, calls=calls, asm=digest(asm))
    return report


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(probe(Path(tmp)), indent=2))
