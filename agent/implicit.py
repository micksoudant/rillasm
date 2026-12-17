"""Research grammar for positional u32 maps and sums. No changes to stable input."""
import ast
import re
from agent.dense import parse, unpack


def expand(source, *, declared=False):
    if not source.isascii() or any(ord(c)<32 and c not in "\n\r\t" for c in source):
        raise ValueError("Use ASCII source and ordinary line endings.")
    lines=[]
    for line in source.splitlines():
        header=r" (a(?:b(?:cd?)?)?k?)" if declared else r"()"
        m=re.fullmatch(r"([a-z][A-Za-z_0-9]*)"+header+r"(:=|=)(.+)",line)
        if not m:
            raise ValueError("Expected name=expr or name:=expr, one per line.")
        name,roles,op,expr=m.groups()
        tree=ast.parse(expr.strip(),mode="eval")
        names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
        if not expr.isascii() or "#" in expr or names-set("abcdk"):
            raise ValueError("Use vectors a to d and optional scalar k.")
        if declared:
            if names-set(roles):
                raise ValueError("Expression references an undeclared input.")
            names=set(roles)
        vectors=sorted(names-set("k"))
        if not vectors or vectors!=list("abcd"[:len(vectors)]):
            raise ValueError("Vector operands must be consecutive starting at a.")
        params=(["o"] if op==":=" else [])+vectors+(["k:u32"] if "k" in names else [])
        lines.append(name+" "+" ".join(params)+op+expr)
    expanded=unpack("\n".join(lines))
    parse(expanded)
    return expanded
