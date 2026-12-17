"""SSE2 lowering for a stateless u8 stream map. SysV x86-64."""
from collections import Counter
from core import Error

OPS = {"+":"paddb", "-":"psubb", "&":"pand", "|":"por", "^":"pxor",
       "min":"pminub", "max":"pmaxub"}
COMPARE = {"==", "!=", "<", "<=", ">", ">="}
SHIFTS = {"psllw", "psrlw"}


def emit(fn):
    def unsupported(reason):
        raise Error("E_DIRECT", reason, fn.line, hint="Use --backend gcc.")
    if (fn.name != "main" or fn.width != "u8" or
            [p.role for p in fn.params] != ["in","out"]):
        unsupported("SSE2 byte filters require main(x,!out):u8:=EXPR.")

    # Number each distinct operation once. Constants hold a repeated 16-bit pair.
    nodes, index = [], {}
    def op(code, a=None, b=None):
        key = code,a,b
        if key not in index:
            index[key] = len(nodes)
            nodes.append(key)
        return index[key]

    def byte(k):
        return op("const", k*257)

    def mask(x):
        a,b = map(lower,x.args)
        if x.kind in ("==","!="):
            return op("pcmpeqb",a,b), x.kind=="!="
        # min(a,b)==a iff a<=b. Reverse the operands or defer inversion.
        keep = a if x.kind in ("<=",">") else b
        return op("pcmpeqb",op("pminub",a,b),keep), x.kind in ("<",">")

    def multiply(x, y):
        if x.kind == "const":
            x,y = y,x
        a = lower(x)
        if y.kind == "const":
            k = y.value
            if k == 255:
                return op("psubb",byte(0),a)
            if k in (2,3):
                twice = op("paddb",a,a)
                return twice if k==2 else op("paddb",twice,a)
            # If no byte can carry, one word multiply handles two bytes.
            bound = 255
            if x.kind == ">>" and x.args[1].kind=="const":
                bound >>= x.args[1].value & 7
            elif x.kind in ("&","min") and x.args[1].kind=="const":
                bound = x.args[1].value
            elif x.kind in COMPARE:
                bound = 1
            if bound*k <= 255:
                return op("pmullw",a,op("const",k))
        # General case: truncate the even products and compute odd products
        # independently so that a carry never leaks across byte boundaries.
        b = lower(y)
        lo = op("pand",op("pmullw",a,b),op("const",255))
        hi = op("pmullw",op("psrlw",a,8),op("psrlw",b,8))
        return op("por",lo,op("psllw",hi,8))

    def lower(x):
        code = x.kind
        if code=="load":
            return op("src")
        if code=="const":
            return byte(x.value)
        if code=="select":
            cond,yes,no = x.args
            m,invert = mask(cond)
            if invert:
                yes,no = no,yes
            a,b = lower(yes),lower(no)
            return op("por",op("pand",a,m),op("pandn",m,b))
        if code in COMPARE:
            m,invert = mask(x)
            return op("pandn" if invert else "pand",m,byte(1))
        if code in OPS:
            return op(OPS[code],*map(lower,x.args))
        if code=="*":
            return multiply(*x.args)
        if code in ("<<",">>"):
            a,b = x.args
            if b.kind!="const":
                unsupported("SSE2 byte shifts require a constant distance.")
            bits = b.value & 7
            base = lower(a)
            if not bits:
                return base
            # Word shifts also move bits between the two adjacent bytes.
            left = code=="<<"
            clean = (255<<bits)&255 if left else 255>>bits
            return op("pand",op("psllw" if left else "psrlw",base,bits),byte(clean))
        unsupported(f"Unsupported byte operation {code}.")

    result = lower(fn.lane)
    uses = Counter()
    for code,a,b in nodes:
        if code not in ("src","const"):
            uses[a] += 1
            if code not in SHIFTS:
                uses[b] += 1

    # Constants stay live across iterations. The source and temporaries are
    # local to one iteration. Reuse a dead first operand for destructive SSE2.
    init, body, regs = [], [], {}
    free = [f"xmm{i}" for i in reversed(range(16))]
    def alloc():
        if not free:
            unsupported("Expression exceeds the SSE2 register budget.")
        return free.pop()

    for i,(code,a,b) in enumerate(nodes):
        if code=="const":
            r = regs[i] = alloc()
            if a:
                init.extend([f"mov eax, {a*65537}", f"movd {r}, eax", f"pshufd {r}, {r}, 0"])
            else:
                init.append(f"pxor {r}, {r}")

    source = index.get(("src",None,None))
    if source is not None:
        regs[source] = alloc()
    for i,(code,a,b) in enumerate(nodes):
        if code in ("src","const"):
            continue
        args = (a,) if code in SHIFTS else (a,b)
        for arg in args:
            uses[arg] -= 1
        if uses[a]==0 and nodes[a][0]!="const":
            dst = regs[a]
        else:
            dst = alloc()
            body.append(f"movdqa {dst}, {regs[a]}")
        body.append(f"{code} {dst}, {b if code in SHIFTS else regs[b]}")
        regs[i] = dst
        for arg in set(args):
            if uses[arg]==0 and nodes[arg][0]!="const" and regs[arg]!=dst:
                free.append(regs[arg])

    out = [".intel_syntax noprefix", ".text", ".p2align 5", ".globl rill_main",
           ".type rill_main, @function", "rill_main:", *init, "xor ecx, ecx",
           "mov r8, rdx", "and r8, -16", "jz .Lbyte_tail", ".p2align 4", ".Lbyte_loop:"]
    if source is not None:
        out.append(f"movdqu {regs[source]}, [rdi + rcx]")
    out.extend([*body, f"movdqu [rsi + rcx], {regs[result]}", "add rcx, 16",
                "cmp rcx, r8", "jb .Lbyte_loop", ".Lbyte_tail:", "cmp rcx, rdx",
                "jae .Lbyte_done", ".Lbyte_one:"])
    if source is not None:
        out.extend(["movzx eax, BYTE PTR [rdi + rcx]",f"movd {regs[source]}, eax"])
    out.extend([*body, f"movd eax, {regs[result]}", "mov [rsi + rcx], al",
                "inc rcx", "cmp rcx, rdx", "jb .Lbyte_one", ".Lbyte_done:", "ret",
                ".size rill_main, .-rill_main", ".att_syntax prefix"])
    return "\n".join(out)+"\n"
