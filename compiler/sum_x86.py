"""SSE2 unsigned byte reductions. SysV input pointer, count -> u64."""
from core import Error

REVERSE = {"==":"==","!=":"!=","<":">",">":"<","<=":">=",">=":"<="}


def emit(fn):
    def unsupported():
        raise Error("E_DIRECT","Direct byte sums support x, x>>7, constants and x compared with a literal.",
                    fn.line,hint="Use --backend gcc for other expressions.")
    lane = fn.lane
    if (fn.name!="main" or fn.width!="u8" or lane.width!="u64"
            or [p.role for p in fn.params]!=["in"]):
        unsupported()
    code = [".intel_syntax noprefix",".text",".p2align 5",".globl rill_main",
            ".type rill_main, @function","rill_main:"]
    def finish():
        return "\n".join(code+["    ret",".size rill_main, .-rill_main",""])

    if lane.kind=="const":
        code.extend([f"    mov rax, {lane.value}","    imul rax, rsi"])
        return finish()

    # Normalize predicates to equality or unsigned <=. Complement the final
    # count when needed, including scalar tails. Out-of-domain bounds are fixed.
    invert = False
    vector = []
    scalar = []
    if lane.kind!="load":
        if (lane.kind==">>" and lane.args[0].kind=="load" and
                lane.args[1].kind=="const" and lane.args[1].value & 63 == 7):
            # x >> 7 is the same predicate as x > 127 for a byte input.
            k,equality,invert = 127,False,True
        else:
            if lane.kind not in REVERSE:
                unsupported()
            op = lane.kind
            x,y = lane.args
            if x.kind=="const":
                x,y = y,x
                op = REVERSE[op]
            if x.kind!="load" or y.kind!="const":
                unsupported()
            k = y.value - int(op in ("<",">="))
            invert = op in ("!=",">",">=")
            equality = op in ("==","!=")
            if not 0<=k<=255:
                always = k>255 and not equality
                code.append("    mov rax, rsi" if always!=invert else "    xor eax, eax")
                return finish()
        if not equality and k==127:
            # One high bit per byte. Mask after the word shift to discard
            # neighboring bits before summation, even for long library calls.
            invert = not invert
            vector = ["psrlw xmm0, 7"]
            scalar = ["shr edx, 7"]
        else:
            code.extend([f"    mov eax, {k*0x01010101}","    movd xmm3, eax",
                         "    pshufd xmm3, xmm3, 0"])
            if equality:
                vector = ["pcmpeqb xmm0, xmm3"]
            else:
                # Saturating subtraction yields zero iff x <= k.
                vector = ["psubusb xmm0, xmm3","pcmpeqb xmm0, xmm2"]
            scalar = [f"cmp edx, {k}", "sete dl" if equality else "setbe dl"]
        code.extend(["    mov eax, 0x01010101","    movd xmm4, eax","    pshufd xmm4, xmm4, 0"])
        vector.append("pand xmm0, xmm4")

    code.extend(["    pxor xmm1, xmm1","    pxor xmm2, xmm2","    xor ecx, ecx",
                 "    mov r8, rsi","    and r8, -16","    jz .Lsum_reduce",
                 "    .p2align 4",".Lsum_loop:","    movdqu xmm0, [rdi + rcx]"])
    code.extend("    "+s for s in vector)
    code.extend(["    psadbw xmm0, xmm2","    paddq xmm1, xmm0","    add rcx, 16",
                 "    cmp rcx, r8","    jb .Lsum_loop",".Lsum_reduce:",
                 "    movhlps xmm0, xmm1","    paddq xmm1, xmm0","    movq rax, xmm1",
                 "    cmp rcx, rsi","    je .Lsum_done",".Lsum_tail:",
                 "    movzx edx, byte ptr [rdi + rcx]"])
    code.extend("    "+s for s in scalar)
    code.extend(["    add rax, rdx","    inc rcx","    cmp rcx, rsi",
                 "    jb .Lsum_tail",".Lsum_done:"])
    if invert:
        code.extend(["    sub rsi, rax","    mov rax, rsi"])
    return finish()
