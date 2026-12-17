"""Direct AVX2 backend for unsigned 32-bit lane expressions, SysV x86-64."""
from core import Error, Lane

GPR = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")
LOW = ("edi", "esi", "edx", "ecx", "r8d", "r9d")
INST = {"+":"vpaddd", "-":"vpsubd", "*":"vpmulld", "|":"vpor", "&":"vpand", "^":"vpxor",
        "min":"vpminud","max":"vpmaxud"}
COMPARE={"==","!=","<","<=",">",">="}
SHIFT={"<<":"vpslld",">>":"vpsrld"}


def emit(fn, unroll):
    def unsupported(reason):
        raise Error("E_DIRECT", reason, fn.line, hint="Use --backend gcc or reduce --unroll.")
    if type(unroll) is not int or unroll not in (1,2,4,8):
        raise Error("E_UNROLL","Direct unroll must be 1, 2, 4 or 8.",fn.line)
    if len(fn.params) > 5 or fn.width != "u32" or fn.lane.width != "u32":
        unsupported("Direct kernels take up to five u32 / buffer arguments.")
    sym = fn.symbol
    n = GPR[len(fn.params)]
    ptr = {p.name:GPR[i] for i,p in enumerate(fn.params) if p.role!="scalar"}
    scalar = {p.name:LOW[i] for i,p in enumerate(fn.params) if p.role=="scalar"}
    label = ".L_" + sym + "_"
    acc = 0 if fn.output else unroll
    out = [".intel_syntax noprefix", ".text", ".p2align 5", f".globl {sym}",
           f".type {sym}, @function", sym + ":"]
    def ins(s):
        out.append("    " + s)

    # Broadcast invariants once. Reserve low registers for independent sums.
    # Modular multiplication distributes over sum. Move invariant factors
    # to the single scalar result, even if intermediate products wrap.
    tree, factors = fn.lane, []
    while acc and tree.kind in ("+","*"):
        left,right=tree.args
        if tree.kind=="+":
            if left!=right:
                break
            factors.append(Lane("const","u32",value=2))
            tree=left
        elif right.kind in ("scalar","const"):
            factors.append(right)
            tree=left
        elif left.kind in ("scalar","const"):
            factors.append(left)
            tree=right
        else:
            break

    def simplify(x):
        if x.kind in ("/","%"):
            unsupported("Direct division and remainder require powers of two.")
        if not x.args:
            return x
        args = tuple(simplify(a) for a in x.args)
        if x.kind == "select":
            cond, yes, no = args
            # Select an unsigned difference only if the minuend is larger.
            # Equality can take either branch because a-a == 0.
            if cond.kind in ("<","<=",">",">="):
                hi,lo = cond.args if cond.kind[0]==">" else cond.args[::-1]
                for diff,zero,pair in ((yes,no,(hi,lo)),(no,yes,(lo,hi))):
                    if (diff.kind=="-" and diff.args==pair and
                            zero.kind=="const" and zero.value==0):
                        return Lane("usub","u32",pair)
            if no.kind == "const" and no.value == 0:
                return Lane("gate","u32",(cond,yes))
            if yes.kind == "const" and yes.value == 0:
                return Lane("unless","u32",(cond,no))
        if x.kind == "*":
            for factor, other in (args,args[::-1]):
                # Unsigned comparisons produce 0 or 1. Consume their mask
                # directly instead of materializing 1 and multiplying.
                if factor.kind in COMPARE:
                    return Lane("gate","u32",(factor,other))
                if factor.kind == "const" and factor.value and not factor.value & (factor.value-1):
                    bits = factor.value.bit_length()-1
                    return Lane("<<","u32",(other,Lane("const","u32",value=bits))) if bits else other
        # Only the last operand can fold a memory read. Use ABI order as
        # the tie-breaker for two loads regardless of source operand order.
        if x.kind in ("+","*","&","|","^","min","max"):
            a,b = args
            if a.kind=="load" and (b.kind!="load" or GPR.index(ptr[a.value])>GPR.index(ptr[b.value])):
                args = b,a
        return Lane(x.kind,"u32",args)

    tree=simplify(tree)

    # A pure sum whose checked tree no longer reads arrays has one term
    # repeated count times. Keep all declared inputs in their ABI positions.
    # Arithmetic is modulo 2**32, so only the low count word contributes.
    def reads_array(x):
        return x.kind=="load" or any(reads_array(a) for a in x.args)

    invariant = not fn.output and not reads_array(tree)
    if invariant:
        acc = 0

    def nonzero(x):
        return x.kind=="!=" and x.args[1].kind=="const" and x.args[1].value==0

    inv = {}
    def broadcasts(x, as_mask=False):
        if x.kind in ("const","scalar"):
            yield x.value
        elif not as_mask and nonzero(x):
            yield from broadcasts(x.args[0])
            yield 1
        elif x.kind in SHIFT:
            yield from broadcasts(x.args[0])
            if x.args[1].kind!="const":
                yield 31
                yield from broadcasts(x.args[1])
        else:
            for i,child in enumerate(x.args):
                yield from broadcasts(child, i==0 and x.kind in ("select","gate","unless"))
            if x.kind in COMPARE and not as_mask:
                yield 1
    for key in (() if invariant and not tree.args else broadcasts(tree)):
        if key in inv:
            continue
        r = 15 - len(inv)
        if r < max(acc, 2):
            unsupported("Too many broadcast constants.")
        inv[key] = r
        if isinstance(key, int):
            ins(f"mov r11d, {key}")
        ins(f"vmovd xmm{r}, " + ("r11d" if isinstance(key, int) else scalar[key]))
        if not invariant:
            ins(f"vpbroadcastd ymm{r}, xmm{r}")

    def address(k, offset):
        scale = 4
        disp = f" + {offset * scale}" if offset else ""
        return f"[{ptr[k]} + rax*{scale}{disp}]"

    def lane(offset, slot, width=8):
        reg = "ymm" if width == 8 else "xmm"
        mov = "vmovd" if width==1 else "vmovq" if width==2 else "vmovdqu"
        free = list(range(15 - len(inv), acc - 1, -1))

        def alloc():
            if not free:
                unsupported("Expression exceeds the vector register budget.")
            return free.pop()

        def release(*regs):
            for r in dict.fromkeys(regs):
                if r not in inv.values():
                    free.append(r)

        def mask(x):
            # For unsigned a>b, max(a,b)==b means false. Keep inversion
            # symbolic for blend, or use and-not when materializing 0/1.
            a,b=map(walk,x.args)
            if x.kind in ("==","!="):
                release(a,b)
                dst=alloc()
                ins(f"vpcmpeqd {reg}{dst}, {reg}{a}, {reg}{b}")
                return dst,x.kind=="!="
            keep,other=(a,b) if x.kind in (">=","<") else (b,a)
            release(other)
            dst=alloc()
            ins(f"vpmaxud {reg}{dst}, {reg}{a}, {reg}{b}")
            ins(f"vpcmpeqd {reg}{dst}, {reg}{dst}, {reg}{keep}")
            release(keep)
            return dst,x.kind in (">","<")

        def walk(x):
            if x.kind in ("const","scalar"):
                return inv[x.value]
            if x.kind=="load":
                dst=alloc()
                ins(f"{mov} {reg}{dst}, {address(x.value,offset)}")
                return dst
            if nonzero(x):
                # min(x,1) equals the unsigned 0/1 result of x!=0.
                src=walk(x.args[0])
                release(src)
                dst=alloc()
                ins(f"vpminud {reg}{dst}, {reg}{src}, {reg}{inv[1]}")
                return dst
            if x.kind in COMPARE:
                dst,invert=mask(x)
                code="vpandn" if invert else "vpand"
                ins(f"{code} {reg}{dst}, {reg}{dst}, {reg}{inv[1]}")
                return dst
            if x.kind in ("gate","unless"):
                m,invert=mask(x.args[0])
                value=walk(x.args[1])
                code="vpandn" if invert != (x.kind=="unless") else "vpand"
                release(m,value)
                dst=alloc()
                ins(f"{code} {reg}{dst}, {reg}{m}, {reg}{value}")
                return dst
            if x.kind=="select":
                m,invert=mask(x.args[0])
                yes,no=map(walk,x.args[1:])
                if invert:
                    yes,no=no,yes
                release(yes,no,m)
                dst=alloc()
                ins(f"vpblendvb {reg}{dst}, {reg}{no}, {reg}{yes}, {reg}{m}")
                return dst
            a,b=x.args
            left=walk(a)
            if x.kind in SHIFT:
                code=SHIFT[x.kind]
                if b.kind=="const":
                    bits=b.value & 31
                    if not bits:
                        return left
                    release(left)
                    dst=alloc()
                    ins(f"{code} {reg}{dst}, {reg}{left}, {bits}")
                else:
                    right=walk(b)
                    release(right)
                    count=alloc()
                    ins(f"vpand {reg}{count}, {reg}{right}, {reg}{inv[31]}")
                    release(count,left)
                    dst=alloc()
                    ins(f"{code[:-1]}vd {reg}{dst}, {reg}{left}, {reg}{count}")
                return dst
            if a==b:
                rhs=f"{reg}{left}"
            elif width>=4 and b.kind=="load":
                rhs=reg.upper()+"WORD PTR "+address(b.value,offset)
            else:
                right=walk(b)
                rhs=f"{reg}{right}"
                release(right)
            if x.kind=="usub":
                dst=alloc()
                ins(f"vpminud {reg}{dst}, {reg}{left}, {rhs}")
                ins(f"vpsubd {reg}{dst}, {reg}{left}, {reg}{dst}")
                release(left)
                return dst
            release(left)
            dst=alloc()
            ins(f"{INST[x.kind]} {reg}{dst}, {reg}{left}, {rhs}")
            return dst

        if acc and width>1 and tree.kind=="load":
            ins(f"vpaddd {reg}{slot}, {reg}{slot}, {reg.upper()}WORD PTR {address(tree.value,offset)}")
            return
        result = walk(tree)
        if fn.output:
            ins(f"{mov} {address(fn.output, offset)}, {reg}{result}")
        elif invariant:
            ins(f"vmovd eax, xmm{result}")
        else:
            ins(f"vpaddd {reg}{slot}, {reg}{slot}, {reg}{result}")

    def finish():
        for factor in factors:
            if factor.kind=="const":
                signed = (factor.value + 2**31) % 2**32 - 2**31
                ins(f"imul eax, eax, {signed}")
            else:
                ins(f"imul eax, {scalar[factor.value]}")
        if not invariant:
            ins("vzeroupper")
        ins("ret")
        out.append(f".size {sym}, .-{sym}")
        return "\n".join(out) + "\n"

    if invariant:
        if tree.kind=="const":
            if not tree.value:
                ins("xor eax, eax")
                return finish()
            ins(f"mov eax, {tree.value}")
        elif tree.kind=="scalar":
            ins(f"mov eax, {scalar[tree.value]}")
        else:
            # Reuse the scalar tail for a single term. VEX.128 instructions
            # never dirty the upper halves. No input pointer is dereferenced.
            lane(0, 0, 1)
        ins(f"imul eax, {LOW[len(fn.params)]}")
        return finish()

    ins("xor eax, eax")
    for j in range(acc):
        ins(f"vpxor xmm{j}, xmm{j}, xmm{j}")
    # For the two rewritten map shapes use a single pair and optional third lane.
    # Unsigned (n-2) <= 1 excludes counts 0, 1 and every count above 3.
    short = fn.output and (tree.kind=="usub" or
                           (tree.kind in INST and any(nonzero(a) for a in tree.args)))
    if short:
        ins(f"lea r10, [{n}-2]")
        ins("cmp r10, 1")
        ins("ja " + label + "body")
        lane(0,0,2)
        ins(f"test {n}, 1")
        ins("jz " + label + "ret")
        lane(2,0,1)
        out.append(label + "ret:")
        if inv:
            ins("vzeroupper")
        ins("ret")
        out.append(label + "body:")
    for width in ([unroll, 1] if unroll > 1 else [1]):
        step = 8 * width
        loop = label + str(width)
        ins(f"mov r10, {n}")
        ins(f"and r10, -{step}")
        ins("cmp rax, r10")
        ins(f"jae {loop}_end")
        out.extend([".p2align 4", loop + ":"])
        for j in range(width):
            lane(8*j, j)
        ins(f"add rax, {step}")
        ins("cmp rax, r10")
        ins("jb " + loop)
        out.append(loop + "_end:")
    if acc:
        stride = acc // 2
        while stride:
            for j in range(stride):
                ins(f"vpaddd ymm{j}, ymm{j}, ymm{j+stride}")
            stride //= 2
        ins("vextracti128 xmm1, ymm0, 1")
        ins("vpaddd xmm0, xmm0, xmm1")
    ins(f"test {n}, 4")
    ins("jz " + label + "small")
    lane(0, 0, 4)
    ins("add rax, 4")
    out.append(label + "small:")
    if acc:
        for shift in (8, 4):
            ins(f"vpsrldq xmm1, xmm0, {shift}")
            ins("vpaddd xmm0, xmm0, xmm1")
    ins(f"cmp rax, {n}")
    ins("jae " + label + "done")
    out.append(label + "tail:")
    lane(0, 0, 1)
    ins("inc rax")
    ins(f"cmp rax, {n}")
    ins("jb " + label + "tail")
    out.append(label + "done:")
    if acc:
        ins("vmovd eax, xmm0")
    return finish()
