"""Direct AVX2 backend for unsigned 32-bit lane expressions, SysV x86-64."""
import ast as A
from language import Error, elem

GPR = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")
LOW = ("edi", "esi", "edx", "ecx", "r8d")
INST = {A.Add: "vpaddd", A.Sub: "vpsubd", A.Mult: "vpmulld",
        A.BitOr: "vpor", A.BitAnd: "vpand", A.BitXor: "vpxor"}


def emit(fn, unroll):
    def unsupported(reason):
        raise Error(fn.node, "E_DIRECT", reason, "Use --backend gcc or reduce --unroll.")
    if not fn.kernel or len(fn.args) > 5 or any(elem(v) != "u32" for v in fn.args.values()):
        unsupported("Direct kernels take up to five u32 / buffer arguments.")
    sym = fn.symbol
    n = GPR[len(fn.args)]
    ptr = dict(zip(fn.args, GPR))
    scalar = dict(zip(fn.args, LOW))
    label = ".L_" + sym + "_"
    acc = 0 if fn.output else unroll
    out = [".intel_syntax noprefix", ".text", ".p2align 5", f".globl {sym}",
           f".type {sym}, @function", sym + ":"]
    def ins(s):
        out.append("    " + s)

    # Broadcast invariants once. Reserve low registers for independent sums.
    # Modular multiplication distributes over sum. Move invariant factors
    # to the single scalar result, even if intermediate products wrap.
    tree, factors = fn.tree, []
    def invariant(x):
        return isinstance(x, A.Constant) or (isinstance(x, A.Name) and x.id not in fn.arrays)
    while acc and isinstance(tree, A.BinOp):
        if isinstance(tree.op,A.Add) and A.dump(tree.left)==A.dump(tree.right):
            factors.append(A.Constant(2))
            tree=tree.left
            continue
        if not isinstance(tree.op,A.Mult):
            break
        if invariant(tree.right):
            factors.append(tree.right)
            tree = tree.left
        elif invariant(tree.left):
            factors.append(tree.left)
            tree = tree.right
        else:
            break

    inv = {}
    for x in A.walk(tree):
        if isinstance(x, A.Constant):
            key = x.value
        elif isinstance(x, A.Name) and x.id not in fn.arrays:
            key = x.id
        else:
            continue
        if key in inv:
            continue
        r = 15 - len(inv)
        if r < max(acc, 2):
            unsupported("Too many broadcast constants.")
        inv[key] = r
        if isinstance(key, int):
            ins(f"mov r11d, {key}")
        ins(f"vmovd xmm{r}, " + ("r11d" if isinstance(key, int) else scalar[key]))
        ins(f"vpbroadcastd ymm{r}, xmm{r}")

    def address(k, offset):
        disp = f" + {offset * 4}" if offset else ""
        return f"[{ptr[k]} + rax*4{disp}]"

    def lane(offset, slot, width=8):
        reg = "ymm" if width == 8 else "xmm"
        mov = "vmovd" if width == 1 else "vmovdqu"
        free = list(range(15 - len(inv), acc - 1, -1))

        def alloc():
            if not free:
                unsupported("Expression exceeds the vector register budget.")
            return free.pop()

        def walk(x):
            if isinstance(x, A.Constant):
                return inv[x.value]
            if isinstance(x, A.Name):
                if x.id in inv:
                    return inv[x.id]
                dst = alloc()
                ins(f"{mov} {reg}{dst}, {address(x.id, offset)}")
                return dst
            left = walk(x.left)
            if A.dump(x.left) == A.dump(x.right):
                rhs = f"{reg}{left}"
            elif width > 1 and isinstance(x.right, A.Name) and x.right.id in fn.arrays:
                rhs = reg.upper() + "WORD PTR " + address(x.right.id, offset)
            else:
                right = walk(x.right)
                rhs = f"{reg}{right}"
                if right not in inv.values():
                    free.append(right)
            if left not in inv.values():
                free.append(left)
            dst = alloc()
            ins(f"{INST[type(x.op)]} {reg}{dst}, {reg}{left}, {rhs}")
            return dst

        if acc and width>1 and isinstance(tree,A.Name) and tree.id in fn.arrays:
            ins(f"vpaddd {reg}{slot}, {reg}{slot}, {reg.upper()}WORD PTR {address(tree.id,offset)}")
            return
        result = walk(tree)
        if fn.output:
            ins(f"{mov} {address(fn.output, offset)}, {reg}{result}")
        else:
            ins(f"vpaddd {reg}{slot}, {reg}{slot}, {reg}{result}")

    ins("xor eax, eax")
    for j in range(acc):
        ins(f"vpxor xmm{j}, xmm{j}, xmm{j}")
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
        for factor in factors:
            if isinstance(factor, A.Constant):
                signed = (factor.value + 2**31) % 2**32 - 2**31
                ins(f"imul eax, eax, {signed}")
            else:
                ins(f"imul eax, {scalar[factor.id]}")
    ins("vzeroupper")
    ins("ret")
    out.append(f".size {sym}, .-{sym}")
    return "\n".join(out) + "\n"
