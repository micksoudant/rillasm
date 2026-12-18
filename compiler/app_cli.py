"""Compile ordered application units and optional checked kernels without running them."""
import os
import re
import sys

from cli import protect, source
from core import Error, parse
import emit

HELP = """Usage: rill app [OPTIONS] FILE.ra ... [FILE.rk ...]
       rill app symbols FILE.ra ... [--json]
       rill app context NAME... FILE.ra ... [--json]
  Supply at least one .ra application file. Kernel files can appear anywhere.
  --emit check|c|asm|obj|exe   check is the default
  --target portable|x86-64|avx2|aarch64|wasm32   portable is the default
  -o FILE   required for obj and exe. Link wasm32 objects with wasm-ld.
  --save-asm FILE   also keep assembly when emitting a native object
  --also-wasm FILE  build a wasm32 object alongside a native object
  --dev             quicker code generation at -O1 for asm, obj or exe
  --reuse FILE      trusted private receipt for unchanged object builds
  --json    structured diagnostics and check result
"""


def arguments(argv):
    files, options = [], {}
    query = argv[0] if argv and argv[0] in ("symbols","context") else None
    names = []
    it = iter(argv[1:] if query else argv)
    for arg in it:
        if arg=="--json":
            continue
        if arg=="--dev" and arg not in options:
            options[arg] = True
        elif arg in ("--emit","--target","-o","--save-asm","--also-wasm","--reuse"):
            value = next(it,None)
            if not value or value.startswith("-") or arg in options:
                raise Error("E_USAGE",f"Expected one value for {arg}.")
            options[arg] = value
        elif not arg.startswith("-") and arg.endswith((".ra",".rk")):
            files.append(arg)
        elif query=="context" and not files and re.fullmatch(r"[a-zA-Z_]\w*",arg):
            names.append(arg)
        else:
            raise Error("E_USAGE",f"Unexpected app argument {arg!r}.")
    if not any(path.endswith(".ra") for path in files):
        raise Error("E_USAGE","Expected at least one .ra application file.")
    mode = options.get("--emit","check")
    target = options.get("--target","portable")
    output = options.get("-o")
    if query:
        if options.keys()-{"-o"} or (query=="context" and not names):
            raise Error("E_USAGE","Use app symbols FILES or app context NAME... FILES.")
        return files,query,target,output,tuple(names) or None,options
    for flag in ("--save-asm","--also-wasm"):
        if flag in options and (mode!="obj" or target=="wasm32"):
            raise Error("E_USAGE",f"Use {flag} FILE with native --emit obj.")
    if "--reuse" in options and mode!="obj":
        raise Error("E_USAGE","Use --reuse FILE with --emit obj.")
    if "--dev" in options and mode not in ("asm","obj","exe"):
        raise Error("E_USAGE","Use --dev with asm, obj or exe.")
    if mode not in ("check","c","asm","obj","exe"):
        raise Error("E_USAGE","Choose check, c, asm, obj or exe.")
    if target!="wasm32" and target not in emit.FLAGS:
        raise Error("E_USAGE",f"Unknown target {target!r}.")
    if mode=="exe" and target=="wasm32":
        raise Error("E_USAGE","Use --emit obj for wasm32 and link with wasm-ld.")
    if mode in ("obj","exe") and not output:
        raise Error("E_USAGE",f"Use --emit {mode} -o PATH.")
    return files,mode,target,output,None,options


def build(files,target,mode,output,selection,options,as_json):
    import app
    units, kernels, names = [], [], set()
    try:
        for path in files:
            try:
                text = source(path)
            except (OSError,UnicodeError) as exc:
                raise Error("E_INPUT",str(exc)) from None
            if path.endswith(".ra"):
                units.append((path,text))
            else:
                for fn in parse(text):
                    if fn.name in names:
                        raise Error("E_DUP",f"Duplicate kernel {fn.name!r}.",fn.line)
                    names.add(fn.name)
                    kernels.append((path,fn))
        path = units[0][0]
        if mode in ("symbols","context"):
            import app_context
            return app_context.query(units,kernels,selection,as_json)
        code = app.translate(units,[fn for _,fn in kernels])
        if app.TRIGRAPH.search(code):
            raise Error("E_INPUT","C11 trigraph in translated application.")
        return compile_c(code,target,mode,output,options)
    except Error as exc:
        if not hasattr(exc,"file"):
            exc.file = path
        raise


def publish(staged):
    # Stage beside each destination. Roll back earlier replacements on a later
    # rename error. Concurrent writers to the same output set are unsupported.
    done = []
    try:
        for src,dst in staged:
            backup = None
            if len(staged)>1 and os.path.exists(dst):
                backup = src+".old"
                os.link(dst,backup)
            os.replace(src,dst)
            done.append((dst,backup))
    except OSError:
        for dst,backup in reversed(done):
            if backup is None:
                os.unlink(dst)
            else:
                os.replace(backup,dst)
        raise


def command(target,mode,options):
    if target=="wasm32":
        cmd = ["clang","--target=wasm32","-ffreestanding","-nostdlib","-O3","-std=c11",
               "-ffp-contract=off","-fno-caret-diagnostics","-ferror-limit=4"]
    else:
        cmd = [emit.cc(target),*emit.c_flags(target),"-fno-diagnostics-show-caret","-fmax-errors=4"]
    cmd.extend(["-fwrapv","-fno-builtin","-Werror","-Wreturn-type","-Wwrite-strings","-Wpointer-sign",
                "-Wsequence-point","-x","c","-"])
    if mode in ("check","c"):
        cmd[cmd.index("-O3")] = "-O0"

    elif "--dev" in options:
        cmd[cmd.index("-O3")] = "-O1"

    return cmd


def compile_c(code,target,mode,output,options):
    import subprocess
    cmd = command(target,mode,options)
    web = options.get("--also-wasm")
    webcmd = command("wasm32","obj",options) if web else None

    def invoke(*args,assembler=False,driver=cmd):
        try:
            if assembler:
                driver = [cmd[0],*emit.FLAGS[target]]
            p = subprocess.run([*driver,*args],input=None if assembler else code,
                               text=True,capture_output=True,
                               env=dict(os.environ,LC_ALL="C"))
        except OSError as exc:
            raise Error("E_TOOLCHAIN",f"Cannot run {driver[0]}: {exc}") from None
        if p.returncode:
            # #line preserves application paths and lines. Columns refer to lowered C.
            loc = re.search(r"^(.+?):([0-9]+):([0-9]+): (?:fatal )?error:",p.stderr,re.M)
            if loc:
                exc = Error("E_CC",p.stderr.strip(),int(loc[2]),int(loc[3]))
                exc.file = loc[1]
                raise exc
            raise Error("E_LINK" if mode=="exe" else "E_CC",p.stderr.strip())
        return p.stdout

    if mode in ("check","c"):
        # GCC's syntax-only pass can miss paths that fall off a non-void function.
        # Request slim compiler IR, then discard it. No linker or machine-code pass.
        if target=="wasm32":
            invoke("-S","-o",os.devnull)
        else:
            try:
                invoke("-flto","-fno-fat-lto-objects","-S","-o",os.devnull)
            except Error as exc:
                if exc.code!="E_CC" or not any(x in str(exc) for x in
                    ("unrecognized command-line option", "LTO support has not been enabled",
                     "does not support LTO", "LTO is not supported",
                     "supported only with linker plugin")):
                    raise
                invoke("-S","-o",os.devnull)
        return code if mode=="c" else "ok\n"
    if mode=="asm":
        return invoke("-S","-o","-")
    assembly = options.get("--save-asm")
    receipt = options.get("--reuse")
    if receipt:
        import app_reuse
        def build_key():
            key = app_reuse.key(cmd,target,bool(assembly),code,invoke("-E"))
            if web:
                key += app_reuse.key(webcmd,"wasm32",False,code,invoke("-E",driver=webcmd))
            return key
        key = build_key()
        if app_reuse.matches(receipt,key,[p for p in (output,assembly,web) if p]):
            return
    from contextlib import ExitStack
    import tempfile
    with ExitStack() as stack:
        staged = []
        def stage(path):
            parent = os.path.realpath(os.path.dirname(path) or ".")
            tmp = stack.enter_context(tempfile.TemporaryDirectory(dir=parent))
            src = os.path.join(tmp,"program")
            staged.append((src,path))
            return src

        obj = stage(output)
        asm = stage(assembly) if assembly else None

        def native():
            if asm:
                invoke("-S","-o",asm)
                invoke("-x","assembler","-c",asm,"-o",obj,assembler=True)
            else:
                invoke("-c" if mode=="obj" else "-lm","-o",obj)

        if web:
            # Join both drivers before releasing staging directories on any error.
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=1) as pool:
                webobj = stage(web)
                try:
                    pending = pool.submit(invoke,"-c","-o",webobj,driver=webcmd)
                except RuntimeError as exc:
                    raise Error("E_TOOLCHAIN",f"Cannot start wasm32 worker: {exc}") from None
                native()
                pending.result()
        else:
            native()
        if receipt:
            if key!=build_key():
                raise Error("E_CHANGED","Build dependencies changed during compilation. Retry.")
            record = app_reuse.record(key,[src for src,_ in staged])
            with open(stage(receipt),"w",encoding="ascii") as f:
                f.write(record)
        publish(staged)


def run(argv,job):
    if not job and argv in (["--help"],["-h"]):
        sys.stdout.write(HELP)
        return 0
    files,mode,target,output,names,options = arguments(argv)
    query = mode in ("symbols","context")
    if job and not query and mode!="check" and not output:
        raise Error("E_USAGE","Batch requires paths for emitted files.")
    paths = []
    for path in (output,options.get("--save-asm"),options.get("--also-wasm"),options.get("--reuse")):
        if path:
            protect(path,files+[prev for prev in paths if os.path.exists(prev)])
            if any(os.path.realpath(path)==os.path.realpath(prev) for prev in paths):
                raise Error("E_PATH","Outputs must have distinct paths.")
            paths.append(path)
    text = build(files,target,mode,output,names,options,"--json" in argv or (job and not output))
    if mode=="check" and "--json" in argv:
        import json
        text = json.dumps(dict(ok=True))+"\n"
    if text is not None:
        if output:
            import edits
            edits.write(output,text)
        elif job and query:
            import json
            return json.loads(text)
        elif not job:
            sys.stdout.write(text)
    return dict(ok=True) if job else 0
