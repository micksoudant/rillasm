"""Checked lanes to native assembly. Target and compiler choices stay out of the parser."""
from core import Error

TYPES = {"u8":"uint8_t", "u16":"uint16_t", "u32":"uint32_t", "u64":"uint64_t",
         "f32":"float", "f64":"double"}
FLAGS = {"portable":(), "x86-64":("-march=x86-64",),
         "avx2":("-march=x86-64", "-mavx2"), "aarch64":("-march=armv8-a",)}


def cc(target):
    from os import uname
    if target not in FLAGS:
        raise Error("E_TARGET", f"Unknown target {target}.")
    host = uname().machine
    if target == "aarch64" and host != "aarch64":
        return "aarch64-linux-gnu-gcc"
    if target in ("avx2", "x86-64") and host != "x86_64":
        return "x86_64-linux-gnu-gcc"
    return "gcc"


def signature(fn,prefix=""):
    typ = TYPES[fn.width]
    forms = {"in":f"const {typ} *restrict ", "out":f"{typ} *restrict ", "scalar":typ+" "}
    params = [forms[p.role]+prefix+"v_"+p.name for p in fn.params] + ["uint64_t "+prefix+"count"]
    result = "void" if fn.output else TYPES[fn.lane.width]
    return f"{result} {fn.symbol}({', '.join(params)})"


def header(funcs, inline=False):
    if inline:
        return "#pragma once\n#include <stdint.h>\n" + "".join("static inline "+definition(f,"rillpriv_") for f in funcs)
    return "#include <stdint.h>\n" + "".join(signature(f,"rillpriv_")+";\n" for f in funcs)


def definition(fn,prefix=""):
    typ = TYPES[fn.lane.width]
    # A wider accumulator alone would still leave narrow products and shifts.
    cast = f"({typ})" if fn.width!=fn.lane.width else ""
    code = [signature(fn,prefix)+" {"]
    # Avoid macro capture in a host header and allow -Wextra when the
    # declared ABI preserves unused or folded-away arguments.
    if prefix:
        code.extend(f"    (void){prefix}v_{p.name};" for p in fn.params)
    if not fn.output:
        code.append(f"    {typ} {prefix}total = 0;")
    code.append(f"    for (uint64_t {prefix}i = 0; {prefix}i < {prefix}count; ++{prefix}i) {{")

    def visit(x):
        op = x.kind
        if op == "load":
            return f"{cast}{prefix}v_{x.value}[{prefix}i]"
        if op == "scalar":
            return cast+prefix+"v_"+x.value
        if op == "const":
            if fn.lane.width.startswith("f"):
                return float(x.value).hex() + ("f" if fn.lane.width=="f32" else "")
            return str(x.value) + ("ULL" if fn.lane.width=="u64" else "U")
        # A typed temporary for each operation enforces rounding and wrap at
        # each node and keeps nested selections linear in the size of the tree.
        if op == "select":
            cond,a,b = map(visit,x.args)
            expr = f"{cond} ? {a} : {b}"
        else:
            a,b = map(visit,x.args)
            if op in ("min","max"):
                cmp = "<" if op=="min" else ">"
                expr = f"{a} {cmp} {b} ? {a} : {b}"
            else:
                # Narrow arithmetic would otherwise promote to signed int.
                if fn.lane.width in ("u8","u16"):
                    a = "(uint32_t)"+a
                if op in ("<<",">>"):
                    b = f"({b} & {int(fn.lane.width[1:])-1}U)"
                expr = f"{a} {op} {b}"
        temp = f"{prefix}t{len(code)}"
        code.append(f"        {typ} {temp} = ({typ})({expr});")
        return temp

    result = visit(fn.lane)
    if fn.output:
        code.append(f"        {prefix}v_{fn.output}[{prefix}i] = {result};")
    else:
        code.append(f"        {prefix}total += {result};")
    code.append("    }")
    if not fn.output:
        code.append(f"    return {prefix}total;")
    return "\n".join(code)+"\n}\n"


def c_source(funcs):
    return "#include <stdint.h>\n" + "".join(definition(f) for f in funcs)


def c_flags(target):
    return ["-O3", "-std=c11", "-ffp-contract=off", "-fno-asynchronous-unwind-tables", *FLAGS[target]]


def assemble(funcs, target, backend, unroll):
    return compile_assembly(funcs,target,backend,unroll)[0]


def compile_assembly(funcs, target, backend, unroll):
    """Return assembly and whether the standalone syscall driver can link it."""
    if target not in FLAGS:
        raise Error("E_TARGET", f"Unknown target {target}.")
    if backend not in ("auto","direct","gcc"):
        raise Error("E_BACKEND", f"Unknown backend {backend}.")
    if type(unroll) is not int or unroll not in (1,2,4,8):
        raise Error("E_UNROLL","Direct unroll must be 1, 2, 4 or 8.")
    # Select a backend for each export. A sibling that needs GCC must
    # not disable a stream kernel's byte operations or its vector tail.
    direct, general = [], []
    for fn in funcs:
        if target in ("x86-64","avx2") and backend!="gcc":
            try:
                if fn.name=="main":
                    direct.append(stream_assembly(fn,target,unroll))
                elif target=="avx2":
                    from avx import emit
                    direct.append(emit(fn,unroll))
                elif backend=="direct":
                    from extrema_x86 import emit
                    direct.append(emit(fn,unroll))
                else:
                    general.append(fn)
                continue
            except Error as exc:
                if backend=="direct" or exc.code!="E_DIRECT":
                    raise
        elif backend=="direct":
            target_hint = "x86-64 or --target avx2" if all(f.name=="main" for f in funcs) else "avx2"
            raise Error("E_DIRECT",f"Direct emission requires --target {target_hint}.",fn.line)
        general.append(fn)
    if general:
        import subprocess
        driver = cc(target)
        command = [driver,*c_flags(target),"-S","-x","c","-","-o","-"]
        try:
            p = subprocess.run(command, input=c_source(general), capture_output=True, text=True)
        except OSError as exc:
            raise Error("E_TOOLCHAIN",f"Cannot run {driver}: {exc}") from None
        if p.returncode:
            raise Error("E_GCC",p.stderr.strip())
        # Keep the compiler's default assembly dialect before Intel-syntax sections.
        direct.insert(0,p.stdout)
    else:
        direct.append('.section .note.GNU-stack,"",@progbits\n')
    return "".join(direct), not general and any(fn.name=="main" for fn in funcs)


def stream_assembly(fn,target,unroll):
    if fn.output:
        from bytes_x86 import emit
    else:
        if target=="avx2" and fn.lane.kind=="*":
            import energy_avx
            if energy_avx.matches(fn):
                return energy_avx.emit(unroll)
        from sum_x86 import emit
    return emit(fn)
