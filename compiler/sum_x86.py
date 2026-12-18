"""SSE2 unsigned byte reductions. SysV input pointer, count -> u64."""
from core import Error, folded

REVERSE = {"==":"==","!=":"!=","<":">",">":"<","<=":">=",">=":"<="}


def distance(lane):
    """Prove a small pure u8 -> u64 expression equals abs(x-k) on its entire domain."""
    todo = [lane]
    for _ in range(31):
        todo.extend(todo.pop().args)
        if not todo:
            break
    else:
        return None

    def value(node,x):
        if node.kind=="load":
            return x
        if node.kind=="const":
            return node.value
        if node.kind=="select":
            condition,yes,no = node.args
            return value(yes if value(condition,x) else no,x)
        a,b = node.args
        return folded(node.kind,node.width,value(a,x),value(b,x)).value

    # f(0) uniquely determines a possible byte reference. Test the far
    # endpoint first to cheaply discard most unrelated expressions.
    k = value(lane,0)
    if k<=255 and all(value(lane,x)==abs(x-k) for x in range(255,0,-1)):
        return k
    return None


def emit(fn):
    def unsupported():
        raise Error("E_DIRECT","Direct byte sums support x, x*x, x>>7, constants, byte distances and literal comparisons.",
                    fn.line,hint="Use --backend gcc for other expressions.")
    lane = fn.lane
    if (fn.name!="main" or fn.width!="u8" or lane.width!="u64"
            or [p.role for p in fn.params]!=["in"]):
        unsupported()
    code = [".intel_syntax noprefix",".text",".p2align 5",".globl rill_main",
            ".type rill_main, @function","rill_main:"]
    def finish():
        return "\n".join(code+["    ret",".size rill_main, .-rill_main",""])

    if lane.kind=="*" and all(arg.kind=="load" for arg in lane.args):
        # The stream ABI admits one input, so both loads refer to the same byte.
        code.extend(_squares())
        return finish()

    if lane.kind=="const":
        code.extend([f"    mov rax, {lane.value}","    imul rax, rsi"])
        return finish()

    # Normalize predicates to equality or unsigned <=. Complement the final
    # count when needed, including scalar tails. Out-of-domain bounds are fixed.
    invert = False
    vector = []
    scalar = []
    high_bit = (lane.kind==">>" and lane.args[0].kind=="load" and
                lane.args[1].kind=="const" and lane.args[1].value & 63 == 7)
    reference = 0
    if lane.kind!="load" and lane.kind not in REVERSE and not high_bit:
        reference = distance(lane)
        if reference is None:
            unsupported()
        if reference:
            scalar = [f"sub edx, {reference}", "mov r9d, edx", "neg edx", "cmovs edx, r9d"]
    elif lane.kind!="load":
        if high_bit:
            # x >> 7 is the same predicate as x > 127 for a byte input.
            k,equality,invert = 127,False,True
        else:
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

    code.append("    pxor xmm1, xmm1")
    if reference:
        code.extend([f"    mov eax, {reference*0x01010101}","    movd xmm2, eax",
                     "    pshufd xmm2, xmm2, 0"])
    else:
        code.append("    pxor xmm2, xmm2")
    code.extend(["    xor ecx, ecx",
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


def _squares():
    # Bound one horizontal sum by 65,536 * 255**2 < 2**32. The 64-bit ABI
    # accepts larger counts than a single driver read, so loop over blocks.
    def vector(address,lo,hi):
        # Split even and odd bytes into nonnegative signed words. PMADDWD
        # forms exact pair sums of squares, each at most 130,050.
        return f"""    movdqu xmm0, [{address}]
    movdqa xmm1, xmm0
    pand xmm0, xmm7
    psrlw xmm1, 8
    pmaddwd xmm0, xmm0
    pmaddwd xmm1, xmm1
    paddd xmm{lo}, xmm0
    paddd xmm{hi}, xmm1"""

    # Share one unrolled scalar epilogue for short calls and final 1..3 bytes.
    tail=[]
    for i in range(7):
        tail.extend([f"    movzx ecx, byte ptr [rdi+{i}]",
                     "    imul ecx, ecx","    add rax, rcx"])
        if i!=6:
            tail.extend(["    dec edx","    jz .Lsq_done"])

    return f"""    xor eax, eax
    test rsi, rsi
    jz .Lsq_done
    mov edx, esi
    cmp rsi, 8
    jb .Lsq_tiny
    pxor xmm4, xmm4
    pcmpeqw xmm7, xmm7
    psrlw xmm7, 8
.Lsq_block:
    mov edx, 65536
    cmp rsi, rdx
    cmovb rdx, rsi
    sub rsi, rdx
    pxor xmm2, xmm2
    pxor xmm3, xmm3
    pxor xmm5, xmm5
    pxor xmm6, xmm6
    sub edx, 32
    jb .Lsq_parts
    .p2align 4
.Lsq_loop:
{vector("rdi",2,3)}
{vector("rdi+16",5,6)}
    add rdi, 32
    sub edx, 32
    jae .Lsq_loop
.Lsq_parts:
    add edx, 32
    jz .Lsq_fold
    test dl, 16
    jz .Lsq_eight
{vector("rdi",2,3)}
    add rdi, 16
.Lsq_eight:
    test dl, 8
    jz .Lsq_four
    movq xmm0, [rdi]
    punpcklbw xmm0, xmm4
    pmaddwd xmm0, xmm0
    paddd xmm2, xmm0
    add rdi, 8
.Lsq_four:
    test dl, 4
    jz .Lsq_fold
    movd xmm1, [rdi]
    punpcklbw xmm1, xmm4
    pmaddwd xmm1, xmm1
    paddd xmm3, xmm1
    add rdi, 4
.Lsq_fold:
    paddd xmm2, xmm5
    paddd xmm3, xmm6
    paddd xmm2, xmm3
    pshufd xmm3, xmm2, 0x4e
    paddd xmm2, xmm3
    pshufd xmm3, xmm2, 0xb1
    paddd xmm2, xmm3
    movd ecx, xmm2
    add rax, rcx
    test rsi, rsi
    jnz .Lsq_block
    and edx, 3
    jz .Lsq_done
.Lsq_tiny:""".splitlines()+tail+[".Lsq_done:"]
