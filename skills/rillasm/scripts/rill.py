#!/usr/bin/env python3
"""Command-line API. Successful text outputs go to stdout unless -o is set."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
from language import Error, parse
import build


def failure(error, path, structured, quiet=False):
    info = error.info
    info.setdefault("file", path)
    if structured:
        import json
        print(json.dumps(dict(schema=1, ok=False, error=info)), file=sys.stderr)
    elif quiet:
        from concise import diagnostic
        print(diagnostic(error),file=sys.stderr)
    else:
        print(f"{info['file']}:{info['line']}:{info['column']} {info['code']} {info['message']}", file=sys.stderr)
        if info['hint']:
            print("  " + info['hint'], file=sys.stderr)
    return 2 if info["code"] == "E_USAGE" else 1


def protect(inputs, outputs):
    if not any(outputs): return
    seen = [Path(p).resolve() for p in inputs]
    for path in outputs:
        if path:
            out = Path(path).resolve()
            if any(out == p or (out.exists() and p.exists() and out.samefile(p)) for p in seen):
                raise Error(None, "E_PATH", "Output would overwrite another input or output.")
            seen.append(out)


COMMANDS=("edit","ref","symbols","fmt","test","compact","expand","check","asm","header","c","build","run","tune")
BACKENDS=("auto","gcc","direct")
UNROLL=(1,2,4,8)


def arguments(argv):
    """Common command-first calls. Send unusual forms and all usage errors to argparse."""
    if not argv or argv[0] not in COMMANDS:
        return full_args(argv)
    from types import SimpleNamespace
    a=SimpleNamespace(command=argv[0],file=".",cache=None,apply=None,name=None,output=None,target=None,
                      backend=None,unroll=None,quiet=False,json=False,sizes=None,emit_best=None,brief=False,args=None)
    i=1
    if i<len(argv) and (argv[i]=="-" or not argv[i].startswith("-")):
        a.file=argv[i]
        i+=1
    while i<len(argv):
        flag=argv[i]
        i+=1
        if flag=="-q":
            a.quiet=True
            continue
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
        elif flag=="--apply": a.apply=val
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
    parser = Parser(allow_abbrev=False, description="RillASM 1.1.0 | Linux x86-64 and AArch64")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--cache", help="trusted private cache directory for generated assembly")
    parser.add_argument("--apply", help="edit a function at this revision from stdin")
    parser.add_argument("--name", help="select symbols or a local function to edit")
    parser.add_argument("file", nargs="?", default=".", help="source file, or - for stdin")
    parser.add_argument("-o", "--output")
    parser.add_argument("--target", choices=build.TARGET)
    parser.add_argument("--backend", choices=BACKENDS)
    parser.add_argument("--unroll", type=int, choices=UNROLL)
    parser.add_argument("-q", dest="quiet", action="store_true", help="short check, symbols, build, test and edit replies or tighter compact source")
    parser.add_argument("--json", action="store_true", help="structured checks and diagnostics")
    parser.add_argument("--sizes", help="tune lengths")
    parser.add_argument("--emit-best", help="tune one length and save an assembly file with measured choices")
    parser.add_argument("--brief", action="store_true", help="omit raw timing samples")
    parser.add_argument("--version", action="version", version="RillASM 1.1.0")
    parser.add_argument("--args", nargs=argparse.REMAINDER, help="pass remaining arguments to run")
    # argparse consumes a literal -- even in REMAINDER. Keep the child argv opaque.
    if "--args" in argv:
        start=argv.index("--args")+1
        if "--" not in argv[:start]:
            args=parser.parse_args(argv[:start])
            args.args=argv[start:]
            return args
    return parser.parse_args(argv)


def validate(a):
    """Check explicit options before filling defaults or touching project files."""
    def usage(message):
        raise Error(None,"E_USAGE",message,"See rill --help.")

    cmd=a.command
    if not a.file or "" in (a.output,a.emit_best,a.cache,a.name,a.apply):
        usage("Expected a nonempty file, directory or name.")
    if a.quiet and (a.json or cmd not in ("check","symbols","build","test","edit","compact")):
        usage("Use -q with check, symbols, compact, edit, build or test without --json.")
    if cmd=="ref" and a.output is not None:
        usage("ref writes to stdout.")
    if cmd not in ("asm","build","run","test"):
        if a.cache is not None or a.backend is not None or a.unroll is not None:
            usage("--cache, --backend and --unroll require asm, build, run or test.")
        if cmd not in ("check","c") and a.target is not None:
            usage("--target requires check, c, asm, build, run or test.")
    if cmd not in ("symbols","edit") and a.name is not None:
        usage("--name requires symbols or edit.")
    if cmd!="edit" and a.apply is not None:
        usage("--apply requires edit.")
    if cmd=="edit" and (a.output is not None or a.file=="-"):
        usage("edit requires a named input and does not accept -o.")
    if cmd!="run" and a.args is not None:
        usage("--args requires run.")
    if cmd in ("run","test") and a.output is not None:
        usage("Use build -o to keep a binary.")
    if cmd!="tune" and (a.emit_best is not None or a.sizes is not None or a.brief):
        usage("--emit-best, --sizes and --brief require tune.")
    a.target=a.target or build.DEFAULT
    a.backend=a.backend or "auto"
    a.unroll=a.unroll or 4
    a.args=a.args or []
    if cmd=="tune":
        if a.sizes is None:
            a.sizes="31,4096,262144"
        lengths=a.sizes.split(",")
        if not 1<=len(lengths)<=16 or any(
                not n.isascii() or not n.isdecimal() or len(n)>7 or not 1<=int(n)<=4194304
                for n in lengths):
            usage("Supply 1..16 decimal sizes in the range 1..4194304.")
        if a.emit_best and len(lengths)!=1:
            usage("--emit-best requires exactly one --sizes length.")


def main():
    a = arguments(sys.argv[1:])
    try:
        validate(a)
    except Error as e:
        return failure(e, "<cli>", a.json)
    try:
        cmd = a.command
        if cmd=="ref":
            from concise import reference
            sys.stdout.write(reference(a.file))
            return 0
        if a.json or cmd in ("symbols","tune"):
            import json
        cache={"dir":a.cache,"status":"bypass"} if a.cache else None
        config = None
        if a.file!="-" and (Path(a.file).is_dir() or Path(a.file).name=="rill.json"):
            from workspace import project
            a.file,cases,config=project(a.file)
        if cmd=="edit":
            from edit import edit
            sys.stdout.write(edit(a.file,a.name or "main",a.apply))
            return 0
        if cmd=="test" and (not config or not cases):
            raise Error(None,"E_PROJECT","test requires a project with at least one test.")
        outputs = [a.output or ("a.out" if a.command=="build" else None), a.emit_best]
        protect([] if a.file=="-" else [a.file], outputs)
        if a.file == "-":
            source = sys.stdin.buffer.read().decode("utf-8").replace("\r\n","\n").replace("\r","\n")
        else:
            source = Path(a.file).read_text(encoding="utf-8")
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
            if a.quiet:
                from concise import declarations
                result=declarations(funcs,table)
            else:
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
                result = "ok\n" if a.quiet else f"OK: {len(funcs)} functions, {sum(f.kernel for f in funcs.values())} kernels\n"
        elif cmd in ("compact","expand"):
            if funcs.project and (len(funcs.files)>1 or any(f.export for f in funcs.values())
                                  or any(r.export for r in funcs.layouts.values())):
                raise Error(None,"E_FORM","Source forms require a single file without imports or exports.")
            from forms import compact, expand, inline
            result = (compact if cmd=="compact" else expand)(source,funcs)
            if a.quiet:
                result=inline(result)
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
                Path(a.emit_best).write_text(tuned,encoding="utf-8")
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
                        print(json.dumps(dict(schema=1,ok=True,passed=passed)) if a.json else
                              f"ok {passed}" if a.quiet else f"OK: {passed} tests")
                        return 0
                    if cmd == "run":
                        import subprocess
                        rc = subprocess.run([*runner,exe,*a.args]).returncode
                        return rc if rc >= 0 else 128 - rc
                    if a.json:
                        print(json.dumps(dict(schema=1, ok=True, target=a.target, binary=exe, routes=routes, cache=cache["status"] if cache else "off")))
                    elif a.quiet:
                        print("ok")
                    return 0
        if a.output:
            Path(a.output).write_text(result,encoding="utf-8")
        else:
            sys.stdout.write(result)
        return 0
    except (Error, OSError, UnicodeError, RecursionError, ValueError) as e:
        return failure(e if isinstance(e, Error) else Error(None, "E_INPUT", str(e)), a.file, a.json, a.quiet)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
