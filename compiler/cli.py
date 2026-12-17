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
  rill batch              one JSON argv array per line, check or emit to file
  Source may be - except with run and batch. Direct: SSE2 main or AVX2 u32.
  dot xy=x*y                         sum
  gain(src,!dst,$k):u16:=src*k       map
  :=255-x                           byte stream from stdin to stdout
  u64=x>127                         count high bytes and print decimal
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
        dest = os.lstat(a.output)
        if not stat.S_ISREG(dest.st_mode):
            raise Error("E_PATH","Output must be a regular file.")
        for src in (a.file,a.against):
            if not src:
                continue
            info = os.fstat(0) if src=="-" else os.stat(src)
            if os.path.samestat(info,dest):
                raise Error("E_PATH","Refusing to overwrite an input.")


def executable(a, asm, standalone, entry):
    runtime = "stream" if entry.output else "sum"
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
        def tool(cmd, text=None):
            p = subprocess.run(cmd,input=text,text=True,capture_output=True)
            if p.returncode:
                raise Error("E_LINK",p.stderr.strip())
        if standalone and driver=="gcc" and sys.platform=="linux":
            obj = str(exe)+".o"
            runtime = Path(__file__).with_name(runtime+".s")
            tool(["as","--64","-o",obj,"-"],asm+runtime.read_text())
            tool(["ld","-static","-pie","--no-dynamic-linker","-z","noexecstack",
                  "-z","noseparate-code","-s",obj,"-o",str(exe)])
        else:
            runtime = Path(__file__).with_name(runtime+".c")
            tool([driver,"-O1","-std=c11",str(runtime),"-x","assembler","-","-o",str(exe)],asm)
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


def batch():
    """Amortize imports across independent jobs. No socket, shell, or result cache."""
    import json
    failed = False
    for line in sys.stdin.buffer:
        try:
            args = json.loads(line)
            if not isinstance(args,list) or not all(isinstance(s,str) and "\0" not in s for s in args):
                raise ValueError
            reply = main(args,job=True)
        except (ValueError,RecursionError):
            reply = dict(ok=False,error=dict(code="E_USAGE",message="Expected a JSON array of strings."))
        failed |= not reply["ok"]
        print(json.dumps(reply),flush=True)
    return int(failed)


def main(argv,job=False):
    if not job and argv==["batch"]:
        return batch()
    if job and (not argv or argv[0] not in ("check","build","asm","header","c")):
        return dict(ok=False,error=dict(code="E_USAGE",message="Expected check, build, asm, header or c."))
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
        if job and (a.file=="-" or (a.command!="check" and not a.output)):
            raise Error("E_USAGE","Batch requires paths for source and emitted files.")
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
            entry = next((f for f in funcs if f.name=="main"),None)
            if a.command!="asm" and entry is None:
                raise Error("E_MAIN","A program needs a stream entry such as :=x or u64=x.")
            if not a.target:
                native = sys.platform=="linux" and os.uname().machine=="x86_64"
                stream = len(funcs)==1 and funcs[0].name=="main"
                a.target = "x86-64" if native and stream else "portable"
            out,standalone = emit.compile_assembly(funcs,a.target,a.backend or "auto",int(a.unroll or 4))
            if a.command!="asm":
                status = executable(a,out,standalone,entry)
                return dict(ok=True) if job else status
        if a.output:
            with open(a.output,"w",encoding="utf-8") as file:
                file.write(out)
        elif job:
            return json.loads(out) if a.json else dict(ok=True)
        else:
            sys.stdout.write(out)
        return dict(ok=True) if job else 0
    except (Error,OSError,ValueError,RecursionError) as exc:
        e = exc if isinstance(exc,Error) else Error("E_INPUT",str(exc))
        if "--json" in argv or job:
            import json
            reply = dict(ok=False,error=dict(file=path,line=e.line,column=e.column,
                                             code=e.code,message=str(e),hint=e.hint))
            if job:
                return reply
            print(json.dumps(reply),file=sys.stderr)
        else:
            print(f"{path}:{e.line}:{e.column} {e.code} {e} {e.hint}".rstrip(),file=sys.stderr)
        return 2 if e.code=="E_USAGE" else 1


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
