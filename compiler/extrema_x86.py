"""Opt-in SSE2 clamp over a disjoint input and output, Linux x86-64 ABI."""
from core import Error


def emit(fn,unroll):
    if (fn.width!="u32" or not fn.output or fn.lane.kind not in ("min","max")
            or len(fn.params)!=3 or {p.role for p in fn.params}!={"out","in","scalar"}
            or {arg.kind for arg in fn.lane.args}!={"load","scalar"}):
        raise Error("E_DIRECT","Baseline direct libraries require a u32 min/max map "
                    "with one array and one scalar.",fn.line,hint="Use --backend auto or try --target avx2 on supported CPUs.")
    reg = {p.role:r for p,r in zip(fn.params,("rdi","rsi","rdx"))}
    x,y,k = reg["in"],reg["out"],"e"+reg["scalar"][1:]
    small = fn.lane.kind=="min"
    label = ".L_"+fn.symbol+"_clip_"
    # x^sign > k^sign (signed) iff x > k (unsigned). Select the difference
    # bits where x should replace k. Unaligned loads never cross the slice.
    lines = [".intel_syntax noprefix",".text",".p2align 5",f".globl {fn.symbol}",
             f".type {fn.symbol}, @function",fn.symbol+":",
             "    xor eax, eax", f"    cmp rcx, {4*unroll}", f"    jb {label}tail",
             f"    movd xmm0, {k}", "    pshufd xmm0, xmm0, 0",
             "    pcmpeqd xmm1, xmm1","    pslld xmm1, 31",
             "    movdqa xmm2, xmm0","    pxor xmm2, xmm1",
             "    mov r8, rcx",f"    and r8, {-4*unroll}",
             ".p2align 5",label+"body:"]
    for i in range(unroll):
        a,b = "xmm"+str(3+2*(i%4)), "xmm"+str(4+2*(i%4))
        lines.extend([f"    movdqu {a}, [{x}+rax*4+{16*i}]",
                      f"    movdqa {b}, {a}", f"    pxor {a}, xmm1",
                      f"    pcmpgtd {a}, xmm2",f"    pxor {b}, xmm0",
                      f"    {'pandn' if small else 'pand'} {a}, {b}",
                      f"    pxor {a}, xmm0",f"    movdqu [{y}+rax*4+{16*i}], {a}"])
    lines.extend([f"    add rax, {4*unroll}","    cmp rax, r8",f"    jb {label}body",
                  label+"tail:","    cmp rax, rcx",f"    je {label}done",
                  label+"once:",f"    mov r9d, [{x}+rax*4]",f"    cmp r9d, {k}",
                  f"    {'cmova' if small else 'cmovb'} r9d, {k}",
                  f"    mov [{y}+rax*4], r9d","    inc rax","    cmp rax, rcx",
                  f"    jb {label}once",label+"done:","    ret",
                  f".size {fn.symbol}, .-{fn.symbol}"])
    return "\n".join(lines)+"\n"
