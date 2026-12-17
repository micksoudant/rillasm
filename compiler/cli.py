"""One language, one parser. No Python source evaluation or syntax detection."""
import os
import sys
from core import Error, parse
import emit

VERSION = "RillASM 2.0.0-dev"
HELP = VERSION + """
  rill check|header|c|asm FILE.rk [-o FILE] [--against BASE.rk] [--json]
  rill build FILE.rk -o EXECUTABLE
  rill run FILE.rk
  asm/build/run: --target portable|x86-64|avx2|aarch64
                 --backend auto|direct|gcc  --unroll 1|2|4|8
  Source may be - for stdin except with run. Direct requires AVX2 and u32.
  dot xy=x*y                         sum
  gain(src,!dst,$k):u16:=src*k       map
  main(x,!y):u8:=255-x               byte stream from stdin to stdout
"""
COMMANDS = ("check","header","c","asm","build","run")
OPTIONS = {"--target":"target","--backend":"backend","--unroll":"unroll",
           "--against":"against","-o":"output","--output":"output"}


def arguments(argv):
    from types import SimpleNamespace
    def usage(message):
        raise Error("E_USAGE",message,hint="See rill --help.")
    if not argv or argv[0] not in COMMANDS:
        usage("Expected a command and file.")
    a = SimpleNamespace(command=argv[0],file=None,output=None,against=None,json=False,
                        target=None,backend=None,unroll=None)
    it = iter(argv[1:])
    for flag in it:
        if flag=="--json":
            a.json = True
        elif flag in OPTIONS:
            value = next(it,None)
            if not value or value.startswith("-") or getattr(a,OPTIONS[flag]) is not None:
                usage(f"Expected one value for {flag}.")
            setattr(a,OPTIONS[flag],value)
        elif flag and (flag=="-" or not flag.startswith("-")) and a.file is None:
            a.file = flag
        else:
            usage(f"Unexpected argument {flag!r}.")
    if not a.file:
        usage("Expected a source file.")
    if a.command=="run" and (a.output or a.file=="-"):
        usage("run requires a source path and uses stdin and stdout for program data.")
    if a.command=="build" and not a.output:
        usage("Use build FILE.rk -o PROGRAM.")
    if a.command not in ("asm","build","run") and (a.target or a.backend or a.unroll):
        usage("Code generation flags require asm, build or run.")
    if a.target and a.target not in emit.FLAGS:
        usage("Unknown target. Choose "+", ".join(emit.FLAGS)+".")
    if a.backend and a.backend not in ("auto","gcc","direct"):
        usage("Choose auto, gcc or direct.")
    if a.unroll and a.unroll not in ("1","2","4","8"):
        usage("Choose unroll 1, 2, 4 or 8.")
    a.target = a.target or "portable"
    return a


def check_interface(funcs, baseline):
    old = {f.name:f.signature for f in baseline}
    for f in funcs:
        if old.pop(f.name,None)!=f.signature:
            raise Error("E_ABI",f"Changed interface for {f.name}.",f.line)
    if old:
        raise Error("E_ABI","Missing declaration for "+next(iter(old))+".")


def protect(a):
    if not a.output:
        return
    import stat
    for src in (a.file,a.against):
        if src and src!="-" and os.path.realpath(src)==os.path.realpath(a.output):
            raise Error("E_PATH","Refusing to overwrite an input.")
    if os.path.lexists(a.output):
        if not stat.S_ISREG(os.lstat(a.output).st_mode):
            raise Error("E_PATH","Output must be a regular file.")
        for src in (a.file,a.against):
            if src and src!="-" and os.path.samefile(src,a.output):
                raise Error("E_PATH","Refusing to overwrite an input.")


def executable(a, asm):
    import subprocess
    import tempfile
    from pathlib import Path
    driver = emit.cc(a.target)
    if a.command=="run" and driver!="gcc":
        raise Error("E_TARGET","Cross compilation requires build.")
    # Link beside the destination so a failed toolchain never replaces an existing program.
    parent = Path(a.output).absolute().parent if a.output else None
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        exe = Path(tmp).absolute()/"program"
        runtime = Path(__file__).with_name("stream.c")
        cmd = [driver,"-O1","-std=c11",str(runtime),"-x","assembler","-","-o",str(exe)]
        p = subprocess.run(cmd,input=asm,text=True,capture_output=True)
        if p.returncode:
            raise Error("E_LINK",p.stderr.strip())
        if a.output:
            os.replace(exe,a.output)
            return 0
        status = subprocess.run([exe]).returncode
        return status if status>=0 else 128-status


def source(path):
    if path=="-":
        return sys.stdin.buffer.read().decode("utf-8")
    with open(path,encoding="utf-8") as file:
        return file.read()


def main(argv):
    if not argv or argv in (["--help"],["-h"]):
        sys.stdout.write(HELP)
        return 0
    if argv==["--version"]:
        print(VERSION)
        return 0
    path = "<cli>"
    try:
        a = arguments(argv)
        path = a.file
        protect(a)
        funcs = parse(source(path))
        if a.against:
            path = a.against
            baseline = parse(source(path))
            path = a.file
            check_interface(funcs,baseline)
        if a.command=="check":
            out = "ok\n"
            if a.json:
                import json
                out = json.dumps(dict(ok=True,abi={f.name:emit.signature(f) for f in funcs}))+"\n"
        elif a.command=="header":
            out = emit.header(funcs)
        elif a.command=="c":
            out = emit.c_source(funcs)
        else:
            if a.command!="asm" and not any(f.name=="main" for f in funcs):
                raise Error("E_MAIN","A program needs main(src,!dst):u8:=EXPR.")
            out = emit.assemble(funcs,a.target,a.backend or "auto",int(a.unroll or 4))
            if a.command!="asm":
                return executable(a,out)
        if a.output:
            with open(a.output,"w",encoding="utf-8") as file:
                file.write(out)
        else:
            sys.stdout.write(out)
        return 0
    except (Error,OSError,UnicodeError,RecursionError) as exc:
        e = exc if isinstance(exc,Error) else Error("E_INPUT",str(exc))
        if "--json" in argv:
            import json
            print(json.dumps(dict(ok=False,error=dict(file=path,line=e.line,column=e.column,
                  code=e.code,message=str(e),hint=e.hint))),file=sys.stderr)
        else:
            print(f"{path}:{e.line}:{e.column} {e.code} {e} {e.hint}".rstrip(),file=sys.stderr)
        return 2 if e.code=="E_USAGE" else 1


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
