"""Compile ordered application units and optional checked kernels without running them."""
import json
import os
import re
import subprocess
import sys
import tempfile

from cli import protect, source
from core import Error, parse
import edits
import emit

HELP = """Usage: rill app [OPTIONS] FILE.ra ... [FILE.rk ...]
  Supply at least one .ra application file. Kernel files can appear anywhere.
  --emit check|c|asm|obj|exe   check is the default
  --target portable|x86-64|avx2|aarch64|wasm32   portable is the default
  -o FILE   required for obj and exe. Link wasm32 objects with wasm-ld.
  --json    structured diagnostics and check result
"""


def arguments(argv):
    files, options = [], {}
    it = iter(argv)
    for arg in it:
        if arg=="--json":
            continue
        if arg in ("--emit","--target","-o"):
            value = next(it,None)
            if not value or value.startswith("-") or arg in options:
                raise Error("E_USAGE",f"Expected one value for {arg}.")
            options[arg] = value
        elif not arg.startswith("-") and arg.endswith((".ra",".rk")):
            files.append(arg)
        else:
            raise Error("E_USAGE",f"Unexpected app argument {arg!r}.")
    if not any(path.endswith(".ra") for path in files):
        raise Error("E_USAGE","Expected at least one .ra application file.")
    mode = options.get("--emit","check")
    target = options.get("--target","portable")
    output = options.get("-o")
    if mode not in ("check","c","asm","obj","exe"):
        raise Error("E_USAGE","Choose check, c, asm, obj or exe.")
    if target!="wasm32" and target not in emit.FLAGS:
        raise Error("E_USAGE",f"Unknown target {target!r}.")
    if mode=="exe" and target=="wasm32":
        raise Error("E_USAGE","Use --emit obj for wasm32 and link with wasm-ld.")
    if mode in ("obj","exe") and not output:
        raise Error("E_USAGE",f"Use --emit {mode} -o PATH.")
    return files,mode,target,output


def build(files,target,mode,output):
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
                    kernels.append(fn)
        path = units[0][0]
        code = app.translate(units,kernels)
        if re.search(r"\?\?[=/'()!<>-]",code):
            raise Error("E_INPUT","C11 trigraph in translated application.")
        return compile_c(code,target,mode,output)
    except Error as exc:
        if not hasattr(exc,"file"):
            exc.file = path
        raise


def compile_c(code,target,mode,output):
    if target=="wasm32":
        cmd = ["clang","--target=wasm32","-ffreestanding","-nostdlib","-O3","-std=c11",
               "-ffp-contract=off"]
    else:
        cmd = [emit.cc(target),*emit.c_flags(target)]
    cmd.extend(["-fwrapv","-fno-builtin","-Werror","-Wreturn-type","-Wwrite-strings","-Wpointer-sign",
                "-Wsequence-point","-x","c","-"])
    if mode in ("check","c"):
        cmd[cmd.index("-O3")] = "-O0"

    def invoke(*args):
        try:
            p = subprocess.run([*cmd,*args],input=code,text=True,capture_output=True,
                               env=dict(os.environ,LC_ALL="C"))
        except OSError as exc:
            raise Error("E_TOOLCHAIN",f"Cannot run {cmd[0]}: {exc}") from None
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
    # Resolve the actual parent before tempfile normalizes symlink/.. components.
    with tempfile.TemporaryDirectory(dir=os.path.realpath(os.path.dirname(output) or ".")) as tmp:
        staged = os.path.join(tmp,"program")
        invoke("-c" if mode=="obj" else "-lm","-o",staged)
        os.replace(staged,output)


def run(argv,job):
    if not job and argv in (["--help"],["-h"]):
        sys.stdout.write(HELP)
        return 0
    files,mode,target,output = arguments(argv)
    if job and mode!="check" and not output:
        raise Error("E_USAGE","Batch requires paths for emitted files.")
    protect(output,files)
    text = build(files,target,mode,output)
    if mode=="check" and "--json" in argv:
        text = json.dumps(dict(ok=True))+"\n"
    if text is not None:
        if output:
            edits.write(output,text)
        elif not job:
            sys.stdout.write(text)
    return dict(ok=True) if job else 0
