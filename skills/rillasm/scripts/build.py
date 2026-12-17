"""Backend selection, C ABI and reproducible compiler flags."""
import platform
import re
from pathlib import Path
from language import Error, CTYPE, INT

HOST = platform.machine()
DEFAULT = {"x86_64":"x86-64","aarch64":"aarch64"}.get(HOST,"portable")
TARGET = {"portable": [], "aarch64": ["-march=armv8-a"], "dispatch": ["-march=x86-64"], "x86-64": ["-march=x86-64"], "avx2": ["-march=x86-64", "-mavx2"],
          "native": ["-march=native"]}
FLAGS = ["-O3", "-std=c11", "-ffp-contract=off", "-fno-semantic-interposition",
         "-fno-asynchronous-unwind-tables"]


def cpu_avx2():
    return platform.machine() == "x86_64" and " avx2 " in Path("/proc/cpuinfo").read_text()


def compiler(target):
    if target=="aarch64" and HOST!="aarch64":
        return "aarch64-linux-gnu-gcc"
    if target in {"avx2","x86-64","dispatch"} and HOST!="x86_64":
        raise Error(None,"E_TARGET","Use portable or aarch64 on this compiler host.")
    return "gcc"


def runner(target):
    if target=="aarch64" and HOST!="aarch64":
        import shutil
        exe=shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")
        if not exe:
            raise Error(None,"E_CPU","Install qemu-aarch64 for cross execution or use build.")
        return [exe]
    if target=="avx2" and not cpu_avx2():
        raise Error(None,"E_CPU","AVX2 unavailable on this host.")
    return []


def gcc(args, source, target="portable"):
    cc=compiler(target)
    import subprocess
    try:
        p = subprocess.run([cc, *args], input=source, text=True, capture_output=True)
    except (FileNotFoundError,PermissionError):
        raise Error(None,"E_TOOLCHAIN",f"Missing {cc}.","Install the target toolchain or use --target portable.") from None
    if p.returncode:
        raise Error(None, "E_GCC", p.stderr.strip())
    return p.stdout


ROOT = Path(__file__).parent
BUF = """#ifndef RILL_BUF_TYPE
#define RILL_BUF_TYPE
typedef struct { uint8_t *p; uint64_t n; } rl_buf;
#endif
"""


def header(funcs):
    decl = "".join(f.proto() + ";\n" for f in funcs.values() if not f.internal)
    return "#include <stdint.h>\n" + (BUF if "rl_buf" in decl else "") + decl


def definitions(funcs,skip):
    code = ""
    for k,f in funcs.items():
        if k not in skip:
            code += ("static inline " if f.internal else "") + f.proto() + ";\n"
        else:
            code += f.proto() + ";\n"
    for k,f in funcs.items():
        if k not in skip:
            code += ("static inline " if f.internal else "") + f.proto() + " {\n"
            if k=="main" and re.search(r"\brl_batch\(",f.body):
                code += "    int guard __attribute__((cleanup(rl_end_batch))) = 0;\n"
            code += f.body + "}\n"
    return code


def uses_display(funcs):
    return any(fn.display for fn in funcs.values())


def c_source(funcs, skip=(), target="portable"):
    compiler(target)
    code = """#include <stdint.h>
#include <stdio.h>
static inline uint64_t rill_priv_pick(const uint64_t *a,uint64_t n,uint64_t i) {
    return i<n ? a[i] : 0;
}
static inline uint64_t rill_priv_index(uint64_t i, uint64_t n) {
    if (i >= n) __builtin_trap();
    return i;
}
"""
    for t,bits in INT.items():
        typ = CTYPE[t]
        code += f"static inline {typ} rill_priv_nz_{t}({typ} v) {{ if (!v) __builtin_trap(); return v; }}\n"
        if t.startswith("i"):
            for kind,op in [("div","/"),("rem","%")]:
                code += f"static inline {typ} rill_priv_{kind}_{t}({typ} a,{typ} b) {{ if (!b || (a==INT{bits}_MIN && b== -1)) __builtin_trap(); return a {op} b; }}\n"
    code += "".join(r.definition() for r in getattr(funcs,"layouts",{}).values())
    body = definitions(funcs,skip)
    # Generated identifiers have fixed prefixes. Quoted user bytes are octal.
    names=set(re.findall(r"\b(?:rill_priv_mulhi|rl_\w+|rv_\w+|RV_CONST|RV_FAST|RV_MASK_FAST|strcmp|strlen)\b",body))
    if "rill_priv_mulhi" in names:
        code += (ROOT/"arithmetic.h").read_text()
    vector = any(k.startswith(("rv_","RV_")) for k in names)
    io = vector or any(k.startswith("rl_") or k in ("strcmp","strlen") for k in names)
    if "cleanup(rl_end_batch)" in body:
        code += "#define RL_BATCH\n"
    # A sole, non-repeating records loop in main can keep read-ahead locally.
    # Otherwise readers share the unconsumed suffix, including across calls.
    inputs=[op for f in funcs.values() for op in f.inputs]
    if "read_byte" in inputs or ("records" in inputs and len(inputs)>1):
        code += "#define RL_SHARED_INPUT\n"
    if io:
        code += BUF + (ROOT/"runtime.h").read_text()
    if "rl_utf8" in names:
        code += (ROOT/"utf8.h").read_text()
    if "rl_rows32" in names:
        code += (ROOT/"raster.h").read_text()
    if uses_display(funcs):
        code += (ROOT/"display.h").read_text()
    dispatch = vector and target=="dispatch" and "main" in funcs
    native = vector and target=="native" and cpu_vbmi()
    if vector and target not in ("portable","aarch64") and HOST=="x86_64":
        if target=="x86-64":
            code += "#include <emmintrin.h>\n"
        elif dispatch or native:
            code += (ROOT/"dispatch.h").read_text()
        else:
            code += "#include <immintrin.h>\n"
        code += "#define RL_SIMD\n"
    vec = (ROOT/"vectors.h").read_text() if vector else ""
    if native:
        code += "#define RL_VBMI\n"
    code += vec + body
    entry = "rill_main()"
    if dispatch:
        # Keep the baseline ABI and target-specific types in separate regions.
        # All string literals in lowered source are escaped by the frontend.
        code += """
#undef RV_CONST
#define RL_VBMI
#pragma GCC push_options
#pragma GCC target("avx512f,avx512bw,avx512vbmi")
"""
        wide = re.sub(r"\brv_", "wide_rv_", vec + body)
        wide = re.sub(r"\brill_(?!priv_(?!m[0-9]+_))", "wide_rill_", wide)
        code += wide + "#pragma GCC pop_options\n"
        entry = '(__builtin_cpu_supports("avx512vbmi") && __builtin_cpu_supports("avx512bw") && __builtin_cpu_supports("avx512f") ? wide_rill_main() : rill_main())'
    if "main" in funcs:
        if io:
            code += "int main(int argc,char **argv) { rl_argc=argc; rl_argv=argv; "
        else:
            code += "int main(void) { "
        code += "return (int)(" + entry + " & 255u); }\n"
    return code


def cpu_vbmi():
    if platform.machine() != "x86_64":
        return False
    flags = Path("/proc/cpuinfo").read_text().split("flags",1)[-1].splitlines()[0].split()
    return all(f in flags for f in ("avx512f","avx512bw","avx512vbmi"))


def assemble(funcs, backend, target, unroll, choices=None, cache=None):
    intel = target not in ("portable","aarch64") and HOST=="x86_64"
    fast = target == "avx2" or (target == "native" and cpu_avx2())
    direct, routes = {}, {}
    for k, f in funcs.items():
        route, width = (choices or {}).get(k, (backend, unroll))
        if f.module and f.kernel and route=="direct":
            raise Error(f.node,"E_DIRECT","Module-local kernels require the GCC backend.")
        if f.kernel and not f.module and route != "gcc":
            try:
                if not fast:
                    raise Error(f.node, "E_TARGET", "Direct code requires --target avx2 or native with AVX2.")
                import avx
                direct[k] = avx.emit(f, width)
            except Error as error:
                if route == "direct" or error.info["code"]=="E_UNROLL":
                    raise
        routes[k] = "avx2" if k in direct else "gcc"
    if backend == "direct" and not direct:
        raise Error(None, "E_DIRECT", "This module has no kernels.")
    asm = ""
    if len(direct) != len(funcs):
        flags = [*FLAGS, *TARGET[target]]
        if "main" in funcs:
            flags.extend(["-ffunction-sections","-fdata-sections"])
        flags += ["-S", *(["-masm=intel"] if intel else []), "-x", "c", "-", "-o", "-"]
        source = c_source(funcs, direct, target)
        def compile_fn():
            return gcc(flags, source, target)
        if cache:
            from reuse import assembly
            asm=assembly(cache,compiler(target),flags,target,source,funcs.sources,compile_fn)
        else:
            asm=compile_fn()
    asm += "".join(direct.values())
    if intel and ".note.GNU-stack" not in asm:
        asm += '.section .note.GNU-stack,"",@progbits\n'
    return asm, routes
