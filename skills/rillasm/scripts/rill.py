#!/usr/bin/env python3
"""Command-line API. Successful text outputs go to stdout unless -o is set."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
from language import Error, parse
import build


def failure(error, path, structured):
    info = error.info
    info.setdefault("file", path)
    if structured:
        import json
        print(json.dumps(dict(schema=1, ok=False, error=info)), file=sys.stderr)
    else:
        print(f"{info['file']}:{info['line']}:{info['column']} {info['code']} {info['message']}", file=sys.stderr)
        if info['hint']:
            print("  " + info['hint'], file=sys.stderr)
    return 1


def protect(inputs, outputs):
    if not any(outputs): return
    seen = [Path(p).resolve() for p in inputs]
    for path in outputs:
        if path:
            out = Path(path).resolve()
            if any(out == p or (out.exists() and p.exists() and out.samefile(p)) for p in seen):
                raise Error(None, "E_PATH", "Output would overwrite another input or output.")
            seen.append(out)


COMMANDS=("symbols","fmt","test","compact","expand","check","asm","header","c","build","run","tune")
BACKENDS=("auto","gcc","direct")
UNROLL=(1,2,4,8)


def arguments(argv):
    """Common command-first calls. Send unusual forms and all usage errors to argparse."""
    if not argv or argv[0] not in COMMANDS:
        return full_args(argv)
    from types import SimpleNamespace
    a=SimpleNamespace(command=argv[0],file=".",cache=None,name=None,output=None,target=build.DEFAULT,
                      backend="auto",unroll=4,json=False,sizes="31,4096,262144",emit_best=None,brief=False,args=[])
    i=1
    if i<len(argv) and (argv[i]=="-" or not argv[i].startswith("-")):
        a.file=argv[i]
        i+=1
    while i<len(argv):
        flag=argv[i]
        i+=1
        if flag=="--json":
            a.json=True
            continue
        if i==len(argv) or argv[i].startswith("-"):
            return full_args(argv)
        val=argv[i]
        i+=1
        if flag in ("-o","--output"): a.output=val
        elif flag=="--target" and val in build.TARGET: a.target=val
        elif flag=="--backend" and val in BACKENDS: a.backend=val
        elif flag=="--unroll" and val in tuple(map(str,UNROLL)): a.unroll=int(val)
        elif flag=="--cache": a.cache=val
        elif flag=="--name": a.name=val
        else: return full_args(argv)
    return a


def full_args(argv):
    import argparse
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            if "--json" in argv[:argv.index("--args") if "--args" in argv else None]:
                failure(Error(None,"E_USAGE",message,"See rill --help."), "<cli>", True)
                self.exit(2)
            super().error(message)
    parser = Parser(allow_abbrev=False, description="RillASM 0.4.0 | Linux x86-64 and AArch64")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--cache", help="trusted private cache directory for generated assembly")
    parser.add_argument("--name", help="filter symbols by local or qualified name")
    parser.add_argument("file", nargs="?", default=".", help="source file, or - for stdin")
    parser.add_argument("-o", "--output")
    parser.add_argument("--target", choices=build.TARGET, default=build.DEFAULT)
    parser.add_argument("--backend", choices=BACKENDS, default="auto")
    parser.add_argument("--unroll", type=int, choices=UNROLL, default=4)
    parser.add_argument("--json", action="store_true", help="structured checks and diagnostics")
    parser.add_argument("--sizes", default="31,4096,262144", help="tune lengths")
    parser.add_argument("--emit-best", help="tune one length and save an assembly file with measured choices")
    parser.add_argument("--brief", action="store_true", help="omit raw timing samples")
    parser.add_argument("--version", action="version", version="RillASM 0.4.0")
    parser.add_argument("--args", nargs=argparse.REMAINDER, default=[], help="pass remaining arguments to run")
    return parser.parse_args(argv)


def main():
    a = arguments(sys.argv[1:])
    try:
        cmd = a.command
        if a.json or cmd in ("symbols","tune"):
            import json
        cache={"dir":a.cache,"status":"bypass"} if a.cache else None
        if cache and cmd not in ("asm","build","run","test"):
            raise Error(None,"E_USAGE","--cache requires asm, build, run or test.")
        config = None
        if a.name and cmd!="symbols":
            raise Error(None,"E_USAGE","--name requires symbols.")
        if cmd=="test" and (a.output or a.args):
            raise Error(None,"E_USAGE","Use rill.json for test arguments and outputs.")
        if a.file!="-" and (Path(a.file).is_dir() or Path(a.file).name=="rill.json"):
            from workspace import project
            a.file,cases,config=project(a.file)
        if cmd=="test" and (not config or not cases):
            raise Error(None,"E_PROJECT","test requires a project with at least one test.")
        if a.emit_best and (a.command != "tune" or "," in a.sizes):
            raise Error(None, "E_PROFILE", "--emit-best requires tune with exactly one --sizes length.")
        outputs = [a.output or ("a.out" if a.command=="build" else None), a.emit_best]
        protect([] if a.file=="-" else [a.file], outputs)
        source = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
        funcs = parse(source,a.file,interface=cmd=="symbols")
        inputs=funcs.files.copy()
        if config:
            inputs.append(config)
        if a.file!="-":
            manifest=Path(a.file).with_name("rill.json")
            if manifest.exists():
                inputs.append(manifest)
        protect(inputs, outputs)
        if cmd=="symbols":
            from workspace import symbols
            table=symbols(funcs,a.name)
            result=json.dumps(dict(schema=1,ok=True,symbols=table),separators=(",",":"))+"\n"
        elif cmd=="fmt":
            from workspace import format_source
            result=format_source(source,a.file)
        elif cmd == "check":
            if a.json:
                signatures = {k: {"abi": None if f.internal else f.proto(), "kernel": f.kernel,
                                  "visibility": "internal" if f.internal else "public"} for k, f in funcs.items()}
                result = json.dumps(dict(schema=1, ok=True, target=a.target, files=funcs.files, functions=signatures)) + "\n"
            else:
                result = f"OK: {len(funcs)} functions, {sum(f.kernel for f in funcs.values())} kernels\n"
        elif cmd in ("compact","expand"):
            if funcs.project and (len(funcs.files)>1 or any(f.export for f in funcs.values())
                                  or any(r.export for r in funcs.layouts.values())):
                raise Error(None,"E_FORM","Source forms require a single file without imports or exports.")
            from forms import compact, expand
            result = (compact if cmd=="compact" else expand)(source,funcs)
        elif cmd == "header":
            result = build.header(funcs)
        elif cmd == "c":
            result = build.c_source(funcs, target=a.target)
        elif cmd == "tune":
            from tune import measure
            report = measure(funcs, a.sizes)
            if a.emit_best:
                choices = {}
                for row in report["results"]:
                    tag = row["best"]
                    choices[row["kernel"]] = ("gcc", 1) if tag == "gcc" else ("direct", int(tag[1:]))
                tuned, _ = build.assemble(funcs, "auto", "avx2", 1, choices)
                Path(a.emit_best).write_text(tuned)
            if a.brief:
                for row in report["results"]:
                    del row["samples_ns"]
            result = json.dumps(report, indent=None if a.brief else 2) + "\n"
        else:
            display = build.uses_display(funcs)
            if cmd!="asm" and display and a.target=="aarch64" and build.HOST!="aarch64":
                raise Error(None,"E_TARGET","Cross builds do not bundle SDL3.")
            asm, routes = build.assemble(funcs, a.backend, a.target, a.unroll, cache=cache)
            if cmd == "asm":
                result = asm
            else:
                if "main" not in funcs:
                    raise Error(None, "E_MAIN", "An executable requires def main() -> u32:", "Use asm for libraries.")
                runner = build.runner(a.target) if cmd in ("run","test") else []
                if cmd == "run" and a.output:
                    raise Error(None, "E_PATH", "Use build -o to keep a binary.")
                if cmd=="build":
                    from contextlib import nullcontext
                    folder=nullcontext()
                else:
                    import tempfile
                    folder=tempfile.TemporaryDirectory()
                with folder as d:
                    exe = (a.output or "a.out") if cmd == "build" else d + "/run"
                    if a.file != "-" and Path(exe).resolve() == Path(a.file).resolve():
                        raise Error(None, "E_PATH", "Output would overwrite source.")
                    libs = ["-lSDL3"] if display else []
                    if a.target=="aarch64" and build.HOST!="aarch64":
                        libs = ["-static"]
                    build.gcc(["-x", "assembler", "-", "-o", exe, "-Wl,--gc-sections", *libs], asm, a.target)
                    if cmd == "test":
                        from workspace import tests
                        passed=tests(runner,exe,cases,config.parent)
                        print(json.dumps(dict(schema=1,ok=True,passed=passed)) if a.json else f"OK: {passed} tests")
                        return 0
                    if cmd == "run":
                        import subprocess
                        rc = subprocess.run([*runner,exe,*a.args]).returncode
                        return rc if rc >= 0 else 128 - rc
                    if a.json:
                        print(json.dumps(dict(schema=1, ok=True, target=a.target, binary=exe, routes=routes, cache=cache["status"] if cache else "off")))
                    return 0
        if a.output:
            Path(a.output).write_text(result)
        else:
            sys.stdout.write(result)
        return 0
    except (Error, OSError, UnicodeError, RecursionError, ValueError) as e:
        return failure(e if isinstance(e, Error) else Error(None, "E_INPUT", str(e)), a.file, a.json)


if __name__ == "__main__":
    sys.exit(main())
