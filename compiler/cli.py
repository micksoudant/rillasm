"""One language, one parser. No Python source evaluation or syntax detection."""
import os
import sys
from core import Error, parse
import emit

VERSION = "RillASM 2.1.0"
HELP = VERSION + """
  rill check|header|c|asm FILE.rk [-o FILE] [--against BASE.rk] [--json]
  rill header FILE.rk --inline       static inline C11 definitions
  rill sig FILE.rk [--only NAME]      declaration prefixes
  rill edit BASE.rk [PATCH] [-o NEW]  NAME EXPR per line, default stdin
            [--only NAME]             one expression for the named target
  rill obj FILE.rk -o OBJECT          native or --target wasm32
  rill wasm FILE.rk -o MODULE         WebAssembly library with memory
  rill app symbols|context NAME... FILE.ra ... [--json]
  rill app --help         app builds, combined output and reuse
  rill app FILE.ra ... [FILE.rk ...] [--emit check|c|asm|obj|exe] [-o FILE]
           [--target portable|x86-64|avx2|aarch64|wasm32] [--json]
  rill build FILE.rk -o EXECUTABLE
  rill run FILE.rk
  asm/obj/build/run: --target portable|x86-64|avx2|aarch64
                 --backend auto|direct|gcc  --unroll 1|2|4|8
  rill prepare            cache compiler modules for later processes
  rill batch              one JSON argv array per line, check or emit to file
  Use file paths for run, batch and edit bases. Direct: SSE2 or AVX2.
  dot xy=x*y                         sum
  gain(src,!dst,$k):u16:=src*k       map
  :=255-x                           byte stream from stdin to stdout
  u64=x>127                         count high bytes and print decimal
"""
COMMANDS = ("check","header","c","asm","obj","wasm","build","run","edit","sig")
OPTIONS = {"--target":"target","--backend":"backend","--unroll":"unroll",
           "--only":"only","--against":"against","-o":"output","--output":"output"}


def arguments(argv):
    from types import SimpleNamespace
    def usage(message):
        raise Error("E_USAGE",message,hint="See rill --help.")
    if not argv or argv[0] not in COMMANDS:
        usage("Expected a command and file.")
    a = SimpleNamespace(command=argv[0],file=None,output=None,against=None,json=False,inline=False,
                        target=None,backend=None,unroll=None,patch=None,only=None)
    it = iter(argv[1:])
    for flag in it:
        if flag=="--json":
            a.json = True
        elif flag=="--inline" and a.command=="header" and not a.inline:
            a.inline = True
        elif flag in OPTIONS:
            value = next(it,None)
            if not value or value.startswith("-") or getattr(a,OPTIONS[flag]) is not None:
                usage(f"Expected one value for {flag}.")
            setattr(a,OPTIONS[flag],value)
        elif flag and (flag=="-" or not flag.startswith("-")) and a.file is None:
            a.file = flag
        elif a.command=="edit" and a.patch is None and flag and (flag=="-" or not flag.startswith("-")):
            a.patch = flag
        else:
            usage(f"Unexpected argument {flag!r}.")
    if not a.file:
        usage("Expected a source file.")
    if a.command=="edit":
        if a.file=="-":
            usage("edit requires a base file. Pass edits on stdin or in a second file.")
        a.patch = a.patch or "-"
    elif a.only and a.command!="sig":
        usage("--only requires edit or sig.")
    if a.command=="run" and (a.output or a.file=="-"):
        usage("run requires a source path and uses stdin and stdout for program data.")
    if a.command=="build" and not a.output:
        usage("Use build FILE.rk -o PROGRAM.")
    if a.command in ("obj","wasm") and not a.output:
        usage(f"Use {a.command} FILE.rk -o PATH.")
    if a.command not in ("asm","obj","build","run") and (a.target or a.backend or a.unroll):
        usage("Code generation flags require asm, obj, build or run.")
    if a.command=="obj" and a.target=="wasm32":
        if a.unroll or a.backend not in (None,"auto"):
            usage("wasm32 objects use Clang without native backend flags.")
        return a
    if a.target and a.target not in emit.FLAGS:
        usage("Unknown target. Choose "+", ".join(emit.FLAGS)+".")
    if a.backend and a.backend not in ("auto","gcc","direct"):
        usage("Choose auto, gcc or direct.")
    if a.unroll and a.unroll not in ("1","2","4","8"):
        usage("Choose unroll 1, 2, 4 or 8.")
    return a


def check_interface(funcs, baseline, baseline_text=None):
    old = {f.name:f for f in baseline}
    for f in funcs:
        expected = old.pop(f.name,None)
        if expected is None:
            raise Error("E_ABI",f"Unexpected declaration for {f.name}.",f.line)
        if expected.signature != f.signature:
            hint = ""
            if baseline_text is not None:
                # Use the caller's spelling, including scalar markers and widening.
                # Only request the declaration on failure. Never echo the body.
                from edits import signatures
                prefix = signatures(baseline_text,[expected]).rstrip()
                if len(prefix) <= 160:
                    hint = "Expected "+prefix
                else:
                    hint = "Use sig on the baseline for the expected declaration."
            raise Error("E_ABI",f"Changed interface for {f.name}.",f.line,hint=hint)
    if old:
        raise Error("E_ABI","Missing declaration for "+next(iter(old))+".")


def protect(output,sources):
    if not output:
        return
    import stat
    for src in sources:
        if src and src!="-" and os.path.realpath(src)==os.path.realpath(output):
            raise Error("E_PATH","Refusing to overwrite an input.")
    if os.path.lexists(output):
        dest = os.lstat(output)
        if not stat.S_ISREG(dest.st_mode):
            raise Error("E_PATH","Output must be a regular file.")
        for src in sources:
            if not src:
                continue
            info = os.fstat(0) if src=="-" else os.stat(src)
            if os.path.samestat(info,dest):
                raise Error("E_PATH","Refusing to overwrite an input.")


def binary(a, funcs, asm=None, standalone=False, entry=None):
    import subprocess
    from contextlib import contextmanager
    wasm = a.command=="wasm" or a.target=="wasm32"
    driver = "clang" if wasm else emit.cc(a.target)
    if a.command=="run" and driver!="gcc":
        raise Error("E_TARGET","Cross compilation requires build.")

    @contextmanager
    def workspace():
        if not a.output:
            import tempfile
            with tempfile.TemporaryDirectory() as tmp:
                yield os.path.join(os.getcwd(),tmp)
            return
        # A build always stages beside the destination for atomic replacement.
        # Preserve symlink/.. path semantics and never reuse an existing name.
        parent = os.path.dirname(os.path.join(os.getcwd(),a.output))
        tmp = os.path.join(parent,".rill-"+os.urandom(16).hex())
        os.mkdir(tmp,0o700)
        try:
            yield tmp
        finally:
            for name in ("program.o","program"):
                try:
                    os.unlink(os.path.join(tmp,name))
                except FileNotFoundError:
                    pass
            try:
                os.rmdir(tmp)
            except OSError:
                # Some toolchains leave additional files after a failed link.
                import shutil
                shutil.rmtree(tmp)

    with workspace() as tmp:
        exe = os.path.join(tmp,"program")
        def tool(cmd, text=None):
            try:
                p = subprocess.run(cmd,input=text,text=True,capture_output=True)
            except OSError as exc:
                raise Error("E_TOOLCHAIN",f"Cannot run {cmd[0]}: {exc}") from None
            if p.returncode:
                raise Error("E_LINK",p.stderr.strip())
        runtime = "stream" if entry and entry.output else "sum"
        if wasm:
            flags = ["-c"] if a.command=="obj" else [
                "-Wl,--no-entry,--export-memory,--export=__heap_base,--strip-all",
                *("-Wl,--export="+fn.symbol for fn in funcs)]
            tool([driver,"--target=wasm32","-ffreestanding","-nostdlib","-O3","-std=c11",
                  "-ffp-contract=off",*flags,"-x","c","-","-o",exe],emit.c_source(funcs))
        elif a.command=="obj":
            if asm is None:
                # A pure GCC module needs no intermediate text assembly.
                tool([driver,*emit.c_flags(a.target),"-x","c","-c","-","-o",exe],
                     emit.c_source(funcs))
            elif driver=="gcc" and sys.platform=="linux":
                tool(["as","--64","-o",exe,"-"],asm)
            else:
                tool([driver,"-x","assembler","-c","-","-o",exe],asm)
        elif standalone and driver=="gcc" and sys.platform=="linux":
            obj = exe+".o"
            with open(os.path.join(os.path.dirname(__file__),runtime+".s"),encoding="utf-8") as file:
                tool(["as","--64","-o",obj,"-"],asm+file.read())
            tool(["ld","-static","-pie","--no-dynamic-linker","-z","noexecstack",
                  "-z","noseparate-code","-s",obj,"-o",exe])
        else:
            runtime = os.path.join(os.path.dirname(__file__),runtime+".c")
            tool([driver,"-O1","-std=c11",runtime,"-x","assembler","-","-o",exe],asm)
        if a.output:
            os.replace(exe,a.output)
            return 0
        status = subprocess.run([exe]).returncode
        return status if status>=0 else 128-status


def source(path):
    if path=="-":
        return sys.stdin.buffer.read().decode("utf-8")
    with open(path,encoding="utf-8",newline="") as file:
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
    if job and (not argv or argv[0] not in COMMANDS+("app",) or argv[0]=="run"):
        return dict(ok=False,error=dict(code="E_USAGE",message="Expected a check or file emission command."))
    if not argv or argv in (["--help"],["-h"]):
        sys.stdout.write(HELP)
        return 0
    if argv==["--version"]:
        print(VERSION)
        return 0
    path = "<cli>"
    try:
        if argv[0]=="app":
            import app_cli
            return app_cli.run(argv[1:],job)
        a = arguments(argv)
        path = a.file
        if job and (a.file=="-" or a.patch=="-" or (a.command!="check" and not a.output)):
            raise Error("E_USAGE","Batch requires paths for source and emitted files.")
        protect(a.output,(a.file,a.against,a.patch))
        text = source(path)
        funcs = parse(text)
        if a.against:
            path = a.against
            baseline_text = source(path)
            baseline = parse(baseline_text)
            path = a.file
            check_interface(funcs,baseline,baseline_text)
            del baseline_text, baseline
        if a.command=="edit":
            import edits
            path = a.patch
            out,changed = edits.apply(text,funcs,source(path),a.only)
            check_interface(changed,funcs)
        elif a.command=="sig":
            import edits
            out = edits.signatures(text,funcs,a.only)
        elif a.command=="check":
            out = "ok\n"
            if a.json:
                import json
                out = json.dumps(dict(ok=True,abi={f.name:emit.signature(f) for f in funcs}))+"\n"
        elif a.command=="header":
            out = emit.header(funcs,a.inline)
        elif a.command=="c":
            out = emit.c_source(funcs)
        else:
            entry = next((f for f in funcs if f.name=="main"),None)
            if a.command in ("build","run") and entry is None:
                raise Error("E_MAIN","A program needs a stream entry such as :=x or u64=x.")
            if not a.target:
                native = sys.platform=="linux" and os.uname().machine=="x86_64"
                a.target = "x86-64" if native and entry else "portable"
            if (a.command=="wasm" or a.command=="obj" and
                    (a.target=="wasm32" or a.backend=="gcc" or
                     a.backend!="direct" and (a.target in ("portable","aarch64")
                                             or a.target=="x86-64" and not entry))):
                status = binary(a,funcs)
                return dict(ok=True) if job else status
            out,standalone = emit.compile_assembly(funcs,a.target,a.backend or "auto",int(a.unroll or 4))
            if a.command!="asm":
                status = binary(a,funcs,out,standalone,entry)
                return dict(ok=True) if job else status
        if a.output:
            if a.command=="edit":
                edits.write(a.output,out)
            else:
                with open(a.output,"w",encoding="utf-8") as file:
                    file.write(out)
        elif job:
            return json.loads(out) if a.json else dict(ok=True)
        else:
            sys.stdout.write(out)
        return dict(ok=True) if job else 0
    except (Error,OSError,ValueError,RecursionError) as exc:
        e = exc if isinstance(exc,Error) else Error("E_INPUT",str(exc))
        path = getattr(e,"file",path)
        message = str(e)
        if argv[0]=="app" and len(message)>768:
            message = message[:768]+f" ... [{len(message)-768} characters omitted]"
        if "--json" in argv or job:
            import json
            reply = dict(ok=False,error=dict(file=path,line=e.line,column=e.column,
                                             code=e.code,message=message,hint=e.hint))
            if job:
                return reply
            print(json.dumps(reply),file=sys.stderr)
        else:
            print(f"{path}:{e.line}:{e.column} {e.code} {message} {e.hint}".rstrip(),file=sys.stderr)
        return 2 if e.code=="E_USAGE" else 1


if __name__=="__main__":
    sys.exit(main(sys.argv[1:]))
