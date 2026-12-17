"""Compose checked unary byte maps for the benchmark, preserving the first ABI."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"compiler"))
from core import Error, parse
from emit import assemble


def compose(stages):
    if not stages:
        raise ValueError("Empty pipeline")
    for fn in stages:
        if fn.width != "u8" or [p.role for p in fn.params] != ["in", "out"]:
            raise ValueError("Expected one input then one output, both u8")

    # Lowerers visit every occurrence even if the Python IR shares a subtree.
    # Bound expanded work and depth before sending it to either emitter.
    def substitute(node):
        if node.kind == "load" and previous is not None:
            return previous
        children = [substitute(arg) for arg in node.args]
        depth = 1 + max((d for _, d, _ in children), default=-1)
        size = 1 + sum(n for _, _, n in children)
        if depth > 256 or size > 4096:
            raise ValueError("Expanded pipeline too large")
        return node._replace(args=tuple(x for x, _, _ in children)), depth, size

    previous = None
    for fn in stages:
        previous = substitute(fn.lane)
    return stages[0]._replace(name="main", lane=previous[0])


def checks():
    a, b = parse("f(a,!out):u8:=a+1\ng(out,!a):u8:=out+out")
    result = compose([a, b])
    if result.signature != a.signature or result.lane.args != (a.lane, a.lane):
        raise AssertionError("Wrong substitution or changed arguments")
    for stages in ([], [b]*14, [a]*257, *(
            [a, parse(source)[0]] for source in (
                "sum(x):u8=x", "m(x,!d):u16:=x", "m(x,y,!d):u8:=x",
                "m(!d,x):u8:=x", "m($x,!d):u8:=x"))):
        try:
            compose(stages)
        except ValueError:
            continue
        raise AssertionError("Expected rejection")

    # Each stage fits direct emission. Combining them can exhaust registers.
    chain = [parse(f":=x^{i}")[0] for i in range(1, 18)]
    for fn in chain:
        assemble([fn], "x86-64", "direct", 4)
    try:
        assemble([compose(chain)], "x86-64", "direct", 4)
    except Error as exc:
        if exc.code != "E_DIRECT" or "register" not in str(exc):
            raise
    else:
        raise AssertionError("Expected SSE2 register exhaustion")
