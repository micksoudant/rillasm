"""Extract a static application graph, optional Linux x86-64 line map and fixed rule trials."""
import argparse
from bisect import bisect_right
import hashlib
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEMO = ROOT / "demos/last-berth"
FILES = ["app/voyage.ra", "app/art.ra", "app/ui.ra", "app/api.ra", "rules.rk", "pigment.rk"]
RILL = ROOT / "rill"
sys.path.insert(0, str(ROOT / "compiler"))
import app
import app_cli
import app_context
import core


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(*args, cwd=DEMO, data=None):
    return subprocess.run(args, cwd=cwd, env=dict(os.environ, LC_ALL="C"), check=True,
                          input=data, stdout=subprocess.PIPE).stdout


class FullIndex(app_context.Index):
    """Retain the entire declaration span, even when the context excerpt is shortened."""

    def entry(self, i, *args, **kwargs):
        row, source, uses, signature = super().entry(i, *args, **kwargs)
        boundary = bisect_right(self.starts, i)
        row["line"] = self.tokens[self.starts[boundary-1]][1]
        row["end"] = self.tokens[self.starts[boundary]-1][1]
        return row, source, uses, signature


def index(sources):
    units = [(path, text) for path, text in sources.items() if path.endswith(".ra")]
    kernels = [(path, k) for path, text in sources.items() if path.endswith(".rk")
               for k in core.parse(text)]
    # Ask the compiler for all declared names before collecting references. This
    # retains forward references and respects shadowing and the compiler's omissions.
    symbols = json.loads(app_context.query(units, kernels, None, True))["symbols"]
    names = {row["name"] for row in symbols}
    types = app.TYPES.copy()
    state = app.Symbols()
    rows = {}
    for path, text in units:
        parser = FullIndex(path, text, types, state)
        for row, _, uses, _ in parser.entries(names):
            rows[row["name"]] = dict(row, refs=sorted(uses & names),
                                     unresolved=sorted(uses - names - app.TYPES.keys()))
    state.finish()
    for path, kernel in kernels:
        for row, _, _, _ in app_context.kernel_entries(path, kernel):
            rows[row["name"]] = dict(row, end=kernel.line, refs=[], unresolved=[])
    if not rows:
        raise ValueError("no declarations to review")
    return rows


def match_text(normal, debug):
    if not normal or normal != debug:
        raise ValueError("Native text differs. Refusing to attribute instructions.")
    return sha(normal)


def line_map(work, files, cwd):
    # The normal object is authoritative. Generate line metadata separately.
    normal, debug = work / "normal.o", work / "debug.o"
    command = [RILL, "app", *files, "--target", "x86-64", "--emit"]
    run(*command, "obj", "-o", normal, cwd=cwd)
    lowered = run(*command, "c", cwd=cwd)
    flags = app_cli.command("x86-64", "obj", {})
    run(*flags, "-g1", "-c", "-o", debug, cwd=cwd, data=lowered)

    def text(obj):
        out = obj.with_suffix(".bin")
        run("objcopy", "-O", "binary", "--only-section=.text", obj, out)
        return out.read_bytes()

    checksum = match_text(text(normal), text(debug))
    listing = run("objdump", "-d", "-Mintel", "--no-show-raw-insn",
                  "-j", ".text", normal).decode()
    instructions = []
    symbol = "?"
    for line in listing.splitlines():
        if label := re.match(r"^[0-9a-f]+ <(.+)>:$", line):
            symbol = label[1]
        elif ins := re.match(r"^\s*([0-9a-f]+):\s+(.+)$", line):
            instructions.append([ins[1], symbol, ins[2].strip()])
    addresses = "".join(row[0] + "\n" for row in instructions)
    locations = run("addr2line", "-j", ".text", "-e", debug,
                    data=addresses.encode()).decode().splitlines()
    labels = {str((cwd / f).resolve()): f for f in files if f.endswith(".ra")}
    lengths = {f: len((cwd / f).read_text().split("\n")) for f in labels.values()}
    by_line = {}
    missing = 0
    for loc, instruction in zip(locations, instructions, strict=True):
        match = re.match(r"(.+):(\d+)", loc)
        if not match or match[1] not in labels or not 1 <= int(match[2]) <= lengths[labels[match[1]]]:
            missing += 1
            continue
        key = labels[match[1]] + ":" + match[2]
        by_line.setdefault(key, []).append(instruction)
    return dict(lines=by_line, missing=missing, total=len(instructions),
                text_sha256=checksum, object_sha256=sha(normal.read_bytes()),
                flags=flags, compiler=run(flags[0], "--version").decode().splitlines()[0])


def benchmark(work):
    # The only runnable inputs are this repository's rules and fixed C harness.
    obj = work / "rules.o"
    exe = work / "time-rules"
    run(RILL, "header", "rules.rk", "-o", work / "rules.h")
    run(RILL, "obj", "rules.rk", "--target", "x86-64", "-o", obj)
    run("gcc", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror",
        "-I", work, HERE / "rules.c", obj, "-o", exe)
    samples = {}
    for line in run(exe).decode().splitlines():
        rule, size, repeats, ns = map(int, line.split())
        name = ["rill_fare", "rill_strike", "rill_mend"][rule]
        group = samples.setdefault(name, {}).setdefault(str(size), dict(repeats=repeats, ns=[]))
        group["ns"].append(ns)
    for group in samples.values():
        for size, cell in group.items():
            if len(cell["ns"]) != 9 or min(cell["ns"]) <= 0:
                raise ValueError("incomplete timing cell")
            cell["median"] = statistics.median(cell["ns"]) / (int(size) * cell["repeats"])
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().split("\n")
               if line.startswith("model name"))
    return dict(samples=samples, cpu=cpu, object_sha256=sha(obj.read_bytes()),
                rules_sha256=sha((DEMO / "rules.rk").read_bytes()),
                harness_sha256=sha((HERE / "rules.c").read_bytes()),
                gcc=run("gcc", "--version").decode().splitlines()[0])


def build(files, cwd, native=False, measure=False):
    if measure and (cwd != DEMO or files != FILES):
        raise ValueError("timing is reserved for the bundled demo")
    sources = {f: (cwd / f).read_text(encoding="utf-8") for f in files}
    rows = index(sources)
    report = dict(symbols=rows, sources={f: s.split("\n") for f, s in sources.items()},
                  hashes={f: sha(s.encode()) for f, s in sources.items()})
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        if native:
            report["native"] = line_map(work, files, cwd)
            if any((cwd / f).read_text(encoding="utf-8") != text for f, text in sources.items()):
                raise ValueError("source changed during native build")
        if measure:
            report["trial"] = benchmark(work)
    return report


def supports_case(report):
    """The authored exercise depends on these exact combat and test definitions."""
    expected = {
        "app/api.ra": "3ced625d7b3f35828121b086f61417d4a65401883783a195942a7d3b2cf27fb2",
        "app/voyage.ra": "db47386653dd023bba8b35e567001f6ce45e3223c85bbd87be8db8f65a511630",
        "rules.rk": "b255472777b870e0beaba4c356cdc59ff3b99b4621c4047e1e26ccbc8889526c",
    }
    return "trial" in report and all(report["hashes"].get(k) == v for k, v in expected.items())


def render(report):
    template = (HERE / "app.html.in").read_text()
    script = (HERE / "app.js").read_text()
    if supports_case(report):
        script += "\n" + (HERE / "roleplay.js").read_text()
    style = (HERE.parent / "byte-review/style.css").read_text()
    data = json.dumps(report, separators=(",", ":"), sort_keys=True).replace("<", "\\u003c")
    return template.replace("@STYLE@", style).replace("@SCRIPT@", script).replace("@DATA@", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", help="relative .ra and .rk files in compiler order")
    parser.add_argument("--native", action="store_true", help="build objects for line attribution")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--measure", action="store_true", help="run the bundled rules microbenchmark")
    mode.add_argument("--recorded", action="store_true", help="include the recorded rules trial")
    parser.add_argument("--roleplay", action="store_true", help="start the bundled combat review simulation")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.roleplay and not args.measure:
        args.recorded = True
    if args.files and (args.measure or args.recorded):
        parser.error("timings apply only to the bundled demo")
    if args.files and (len(set(args.files)) != len(args.files) or not any(f.endswith(".ra") for f in args.files)
                       or any(Path(f).is_absolute() or f.startswith("-") or
                              not f.endswith((".ra", ".rk")) for f in args.files)):
        parser.error("provide distinct relative source paths including a .ra unit")
    try:
        report = build(args.files or FILES, Path.cwd() if args.files else DEMO,
                       args.native, args.measure)
        if args.recorded:
            trial = json.loads((HERE / "trial.json").read_text())
            if (trial["rules_sha256"] != report["hashes"]["rules.rk"] or
                    trial["harness_sha256"] != sha((HERE / "rules.c").read_bytes())):
                raise ValueError("the recorded trial has stale inputs")
            report["trial"] = trial
        if args.roleplay:
            if not supports_case(report):
                raise ValueError("the review exercise needs the matching Last Berth sources")
            report["start_case"] = True
        print(json.dumps(report, sort_keys=True) if args.json else render(report))
    except (OSError, ValueError, core.Error, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
