"""Opt-in AVX2 byte energy. SysV input pointer, count -> u64."""


def matches(fn):
    return (not fn.output and fn.width=="u8" and fn.lane.width=="u64"
            and [p.role for p in fn.params]==["in"]
            and fn.lane.kind=="*" and all(a.kind=="load" for a in fn.lane.args))


def emit(unroll):
    # The driver may call once per read, but the public ABI can pass any
    # count. Bound each dword reduction by 65,536 * 255**2 < 2**32.
    size=16*unroll
    code=[".intel_syntax noprefix",".text",".p2align 5",".globl rill_main",
          ".type rill_main, @function","rill_main:"]

    def ins(*lines):
        code.extend("    "+s for s in lines)

    def chunks(count):
        # A pair of groups shares one full-width load. Separate even/odd
        # bytes as unsigned words before signed multiply-add.
        if count==1:
            ins("vpmovzxbw ymm8, [rdi]","vpmaddwd ymm8, ymm8, ymm8",
                "vpaddd ymm0, ymm0, ymm8")
            return
        for i in range(0,count,2):
            ins(f"vmovdqu ymm8, [rdi+{16*i}]","vpsrlw ymm9, ymm8, 8",
                "vpand ymm8, ymm8, ymm10","vpmaddwd ymm8, ymm8, ymm8",
                "vpmaddwd ymm9, ymm9, ymm9",f"vpaddd ymm{i}, ymm{i}, ymm8",
                f"vpaddd ymm{i+1}, ymm{i+1}, ymm9")

    ins("xor eax, eax","test rsi, rsi","jz .Ldone",
        "mov edx, esi","cmp rsi, 8","jb .Ltiny")
    if unroll>1:
        ins("vpcmpeqw ymm10, ymm10, ymm10","vpsrlw ymm10, ymm10, 8")
    code.append(".Lblock:")
    ins("mov edx, 65536","cmp rsi, rdx","cmovb rdx, rsi","sub rsi, rdx")
    for i in range(unroll):
        ins(f"vpxor xmm{i}, xmm{i}, xmm{i}")
    ins(f"sub edx, {size}","jb .Lrest",".p2align 4")
    code.append(".Lloop:")
    chunks(unroll)
    ins(f"add rdi, {size}",f"sub edx, {size}","jae .Lloop")
    code.append(".Lrest:")
    ins(f"add edx, {size}","jz .Lfold")
    width=unroll//2
    while width:
        ins(f"test dl, {16*width}",f"jz .Lskip{width}")
        chunks(width)
        ins(f"add rdi, {16*width}")
        code.append(f".Lskip{width}:")
        width//=2
    # VEX movq and movd clear the rest before widening.
    for n,mov in ((8,"vmovq"),(4,"vmovd")):
        ins(f"test dl, {n}",f"jz .Lpart{n}",f"{mov} xmm8, [rdi]",
            "vpmovzxbw ymm8, xmm8","vpmaddwd ymm8, ymm8, ymm8",
            "vpaddd ymm0, ymm0, ymm8",f"add rdi, {n}")
        code.append(f".Lpart{n}:")
    code.append(".Lfold:")
    width=unroll//2
    while width:
        for i in range(width):
            ins(f"vpaddd ymm{i}, ymm{i}, ymm{i+width}")
        width//=2
    ins("vextracti128 xmm8, ymm0, 1","vpaddd xmm0, xmm0, xmm8",
        "vpshufd xmm8, xmm0, 0x4e","vpaddd xmm0, xmm0, xmm8",
        "vpshufd xmm8, xmm0, 0xb1","vpaddd xmm0, xmm0, xmm8",
        "vmovd ecx, xmm0","add rax, rcx","test rsi, rsi","jnz .Lblock",
        "vzeroupper","and edx, 3","jz .Ldone")
    code.append(".Ltiny:")
    for i in range(7):
        ins(f"movzx ecx, byte ptr [rdi+{i}]","imul ecx, ecx","add rax, rcx")
        if i!=6:
            ins("dec edx","jz .Ldone")
    code.extend([".Ldone:","    ret",".size rill_main, .-rill_main",""])
    return "\n".join(code)
