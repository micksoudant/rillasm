"""Measure standalone u32 kernels, after checking every candidate against a lane oracle."""
import ast as A
import ctypes as C
import operator
import os
from pathlib import Path
import random
import re
import statistics
import subprocess
import tempfile
from language import Error
import build

U = C.c_uint32
N = C.c_uint64
P = C.POINTER(U)
MASK = (1 << 32) - 1
OPS = {A.LShift:lambda a,b:a<<(b&31), A.RShift:lambda a,b:a>>(b&31),
       A.Lt:operator.lt, A.LtE:operator.le, A.Gt:operator.gt, A.GtE:operator.ge,
       A.Eq:operator.eq, A.NotEq:operator.ne, A.Add: operator.add, A.Sub: operator.sub, A.Mult: operator.mul,
       A.BitXor: operator.xor, A.BitAnd: operator.and_, A.BitOr: operator.or_}


def oracle(tree, values):
    if isinstance(tree, A.Name):
        return values[tree.id]
    if isinstance(tree, A.Constant):
        return tree.value
    if isinstance(tree,A.Compare):
        return int(OPS[type(tree.ops[0])](oracle(tree.left,values),oracle(tree.comparators[0],values)))
    if isinstance(tree,A.IfExp):
        return oracle(tree.body if oracle(tree.test,values) else tree.orelse,values)
    return OPS[type(tree.op)](oracle(tree.left, values), oracle(tree.right, values)) & MASK


def inputs(fn, n, seed):
    rng = random.Random(seed)
    args = {}
    keep = []
    for key, param in fn.params.items():
        if param.array:
            # One word off alignment, with sentinels before and after the output.
            data = (U * (n + 2))()
            data[0] = data[n+1] = 0xDEADBEEF
            for i in range(n):
                data[i+1] = rng.getrandbits(32)
            args[key] = C.cast(C.byref(data, 4), P)
            keep.append(data)
        else:
            args[key] = rng.getrandbits(32)
    return args, keep


def verify(lib, fn, variants, lengths):
    kinds = [P if p.array else U for p in fn.params.values()]
    for n in lengths:
        args, keep = inputs(fn, n, 0xFACE + n)
        expected = [oracle(fn.tree, {k: (v[i] if isinstance(v, P) else v)
                                     for k, v in args.items()}) for i in range(n)]
        for tag in variants:
            run = getattr(lib, tag + "_" + fn.symbol)
            run.argtypes, run.restype = kinds + [N], None if fn.output else U
            if fn.output:
                dest = args[fn.output]
                for i, v in enumerate(expected):
                    dest[i] = v ^ MASK
            result = run(*args.values(), n)
            valid = ((dest[:n] == expected and dest[-1] == dest[n] == 0xDEADBEEF)
                     if fn.output else result == sum(expected) & MASK)
            if not valid:
                raise Error(fn.node, "E_VERIFY", f"{tag} failed {fn.symbol} at length {n}.")


def timer(fn, tags):
    args = ", ".join(["v_" + k for k in fn.args] + ["count"])
    proto = fn.proto()
    code = ""
    for tag in tags:
        sym = tag + "_" + fn.symbol
        code += proto.replace(fn.symbol, sym, 1) + ";\n"
        params = proto.split("(", 1)[1][:-1]
        code += f"""uint64_t time_{sym}({params}, uint64_t repeats) {{
    uint64_t t = now();
    for (uint64_t j = 0; j < repeats; ++j) {sym}({args});
    return now() - t;
}}
"""
    return code


def tag_symbols(asm, tag):
    return re.sub(r"(?<![A-Za-z0-9_])rill_|(?<=\.L_)rill_", tag + "_rill_", asm)


def measure(funcs, sizes, baseline=None, control=None, *, comparison_objects=None):
    if not build.cpu_avx2():
        raise Error(None, "E_CPU", "Tuning requires Linux x86-64 with AVX2.")
    if any(not f.kernel for f in funcs.values()):
        raise Error(None, "E_TUNE", "Provide a module containing only u32 kernels.")
    sizes = [int(x) for x in sizes.split(",")]
    if not 1 <= len(sizes) <= 16 or not all(1 <= n <= 4194304 for n in sizes):
        raise Error(None, "E_SIZE", "Supply 1..16 sizes in the range 1..4194304.")
    variants = {"gcc": ("gcc", 1), **{f"u{u}": ("direct", u) for u in (1, 2, 4, 8)}}
    assembly = ""
    for tag, (backend, u) in variants.items():
        asm, _ = build.assemble(funcs, backend, "avx2", u)
        if assembly:
            asm = "".join(line for line in asm.splitlines(True) if ".note.GNU-stack" not in line)
        assembly += tag_symbols(asm, tag)
    tags = list(variants) + list(comparison_objects or {})
    if baseline:
        tags.append("c")
    def candidates(fn):
        if control and fn.node.name == control[0]:
            return tags + ["factored"]
        return tags
    harness = """#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>
static uint64_t now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
""" + "".join(timer(f, candidates(f)) for f in funcs.values())
    lengths = [*range(0, 70), 95, 96, 97, 127, 128, 129, 257, 1025]
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), "unknown")
    report = dict(cpu=cpu, gcc=subprocess.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
                  flags=build.FLAGS + build.TARGET["avx2"], verified_lengths=len(lengths),
                  samples=9, unit="median ns/element", results=[])
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        (path/"kernels.s").write_text(assembly)
        (path/"timer.c").write_text(harness)
        sources = [str(path/"kernels.s"), str(path/"timer.c")]
        sources.extend(map(str,(comparison_objects or {}).values()))
        if baseline:
            c = path/"baseline.c"
            c.write_text("".join(f"#define {k} c_rill_{k}\n" for k in funcs) + baseline)
            sources.append(str(c))
        if control:
            symbol, source = control
            c = path/"control.c"
            c.write_text(f"#define {symbol} factored_rill_{symbol}\n" + source)
            sources.append(str(c))
        build.gcc([*build.FLAGS, *build.TARGET["avx2"], "-shared", "-fPIC",
                   *sources, "-o", str(path/"bench.so")], "")
        lib = C.CDLL(str(path/"bench.so"))
        for fn in funcs.values():
            verify(lib, fn, candidates(fn), lengths)
        old = os.sched_getaffinity(0)
        try:
            os.sched_setaffinity(0, {min(old)})
            report["logical_cpu"] = min(old)
            for k, fn in funcs.items():
                timers = {}
                for tag in candidates(fn):
                    f = getattr(lib, "time_" + tag + "_" + fn.symbol)
                    f.argtypes = [P if p.array else U for p in fn.params.values()] + [N, N]
                    f.restype = N
                    timers[tag] = f
                for n in sizes:
                    args, keep = inputs(fn, n, 42)
                    repeats = max(4, 2000000 // n)
                    samples = {tag: [] for tag in timers}
                    order = list(timers)
                    rng = random.Random(n)
                    for trial in range(10):
                        rng.shuffle(order)
                        for tag in order:
                            dt = timers[tag](*args.values(), n, repeats)
                            if trial:
                                samples[tag].append(dt / (n * repeats))
                    times = {tag: round(statistics.median(v), 5) for tag, v in samples.items()}
                    choice = min(variants, key=times.get)
                    report["results"].append(dict(kernel=k, n=n, ns=times, best=choice,
                        flags="--target avx2 --backend " + ("gcc" if choice=="gcc" else
                              "direct --unroll " + choice[1:]),
                        samples_ns={k: [round(x, 5) for x in v] for k, v in samples.items()}))
        finally:
            os.sched_setaffinity(0, old)
    return report
