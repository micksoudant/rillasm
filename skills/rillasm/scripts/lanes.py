"""Checked lane expressions shared by the C and direct vector emitters."""
import ast as A
from dataclasses import dataclass


@dataclass(frozen=True)
class Lane:
    kind: str
    width: str
    args: tuple = ()
    value: object = None


def checked(x,fn,t):
    from language import Error, INT, CMP, OPS, literal
    def sub(y):
        return checked(y,fn,t)
    if isinstance(x,A.Name) and x.id in fn.args and x.id!=fn.output:
        return Lane("load" if x.id in fn.arrays else "scalar",t,value=x.id)
    if isinstance(x,A.Constant):
        literal(x,t)
        return Lane("const",t,value=x.value)
    if isinstance(x,A.BinOp):
        op=OPS.get(type(x.op))
        if op not in (("+","-","*","^","|","&","<<",">>") if t in INT else ("+","-","*")):
            raise Error(x,"E_OP",f"Unsupported operator for {t} kernel.")
        a,b=sub(x.left),sub(x.right)
        # Both subtrees are already checked. Pure unsigned lanes have no
        # side effects or traps, so these identities cannot hide one.
        if t in INT:
            for c,other in ((a,b),(b,a)):
                if c.kind=="const" and c.value==0:
                    if op in ("&","*"):
                        return c
                    if op in ("+","^","|"):
                        return other
                if c.kind=="const" and c.value==1 and op=="*":
                    return other
            if a==b and op in ("^","-"):
                return Lane("const",t,value=0)
        return Lane(op,t,(a,b))
    if t in INT and isinstance(x,A.Compare) and len(x.ops)==1 and type(x.ops[0]) in CMP:
        return Lane(CMP[type(x.ops[0])],t,(sub(x.left),sub(x.comparators[0])))
    if t in INT and isinstance(x,A.IfExp) and isinstance(x.test,A.Compare):
        cond,left,right=sub(x.test),sub(x.body),sub(x.orelse)
        if cond.kind in ("<","<=",">",">="):
            small,large=cond.args if cond.kind.startswith("<") else cond.args[::-1]
            if (left,right)==(large,small):
                return Lane("max",t,(left,right))
            if (left,right)==(small,large):
                return Lane("min",t,(left,right))
        return Lane("select",t,(cond,left,right))
    raise Error(x,"E_LANE","Invalid kernel operand.",
                "Use array names, scalars and literals. Omit indices. Conditional lanes require one unsigned comparison.")


def c_expr(node):
    from language import CTYPE, INT, literal
    op,t=node.kind,node.width
    if op in ("load","scalar"):
        return "v_"+node.value+("[i]" if op=="load" else "")
    if op=="const":
        return literal(A.Constant(node.value),t)
    c=CTYPE[t]
    if op=="select":
        cond,a,b=map(c_expr,node.args)
        return f"(({c})(({cond}) ? ({a}) : ({b})))"
    a,b=map(c_expr,node.args)
    if op in ("max","min"):
        cmp=">" if op=="max" else "<"
        return f"(({c})(({a}) {cmp} ({b}) ? ({a}) : ({b})))"
    if t in ("u8","u16"):
        a=f"(uint32_t)({a})"
    if op in ("<<",">>"):
        b=f"(({b}) & {INT[t] - 1}u)"
    return f"(({c})(({a}) {op} ({b})))"


def strength(node):
    """AVX2 mullo by 2^k is a logical shift, modulo the lane width."""
    args=tuple(strength(a) for a in node.args)
    if node.kind=="*":
        for factor,other in (args,args[::-1]):
            if factor.kind=="const" and factor.value and not factor.value & (factor.value-1):
                bits=factor.value.bit_length()-1
                return Lane("<<","u32",(other,Lane("const","u32",value=bits))) if bits else other
    return Lane(node.kind,node.width,args,node.value)
