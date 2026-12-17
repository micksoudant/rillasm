"""Checked application IR intrinsics. No source text is interpolated as C."""
import ast as A
import re

# Result, operands. Effectful value operations must be separate assignments.
OPS = {
    "window": ("void","text","u64","u64","u64"), "present": ("void","buf"),
    "keys": ("u64",), "ticks": ("u64",), "waitns": ("void","u64"),
    "fill32": ("void","buf","u64","u64","u32"),
    "argc": ("u64",), "arg": ("text","u64"), "first": ("u64",), "argument": ("text",),
    "number": ("u64","text"), "source": ("void","text"), "fail": ("void","text"),
    "say": ("void","text"), "read": ("u64","buf","u64","u64"),
    "write": ("void","buf","u64","u64"), "copy": ("void","buf","u64","buf","u64","u64"),
    "slice": ("buf","buf","u64","u64"),
    "get": ("v64","buf","u64"), "put": ("void","buf","u64","v64","u64"),
    "perm": ("v64","v64","v64"), "table": ("v64","v64","v64","v64"),
    "bits": ("v64","v64","v64"), "pair8": ("v64","v64","v64"), "pair16": ("v64","v64","v64"),
    "mask": ("u64","v64"), "match": ("u64","v64","u8"), "splat": ("v64","u8"),
    "pop": ("u64","u64"),
}
SPECIAL = {"wide":"u64", "option":"text", "lanes":"v64", "ascii64":"v64", "inverse":"v64",
           "lookup":"u8", "buffer":"buf"}
RESULT = {**{k:v[0] for k,v in OPS.items()}, **SPECIAL}
VOPS = {A.Add:"add", A.Sub:"sub", A.BitOr:"or", A.BitAnd:"and", A.BitXor:"xor"}


def quoted(s):
    if "\0" in s:
        raise ValueError("Text cannot contain NUL.")
    return '"' + "".join(f"\\{c:03o}" for c in s.encode("utf8")) + '"'


def literal(x, kind):
    if not isinstance(x,A.Constant) or type(x.value) is not kind:
        raise ValueError(f"Expected a {kind.__name__} literal.")
    return x.value


def options(spec):
    shorts, opts, names = "", [], []
    for word in spec.split():
        valid = re.fullmatch(r"(?:([a-zA-Z0-9])/)?([a-zA-Z][a-zA-Z0-9-]*)(=?)", word)
        if not valid:
            raise ValueError("Expected options such as v/verbose o/output= help")
        short, long, takes = valid.groups()
        if short:
            shorts += short + (":" if takes else "")
        opts.append('{"%s",%d,0,%d}' % (long,bool(takes),256+len(names)))
        names.append(quoted(short or long))
    if not names:
        raise ValueError("Empty option specification.")
    return ('rl_option("' + shorts + '",(const struct option[]){' + ",".join(opts) +
            ',{0,0,0,0}},(const char*[]){' + ",".join(names) + "})")


def emit(lower, x, key):
    args = x.args
    if x.keywords:
        raise ValueError("Use positional arguments.")
    if key in ("read","option") and x is not lower.effect:
        raise ValueError("Use a separate assignment for read or option.")
    if key in OPS:
        result, *params = OPS[key]
        if key == "put" and len(args)==3:
            args = [*args, A.Constant(value=64)]
        if len(params)!=len(args):
            raise ValueError(f"Expected {key}({', '.join(params)})")
        values = [lower.expr(a,t) for a,t in zip(args,params)]
        if key in ("argc","first","argument"):
            return {"argc":"((uint64_t)rl_argc)", "first":"((uint64_t)optind)",
                    "argument":'(optarg ? optarg : "")'}[key]
        if key == "pop":
            return f"((uint64_t)__builtin_popcountll({values[0]}))"
        if key == "fail":
            key = "die"
        prefix = "rv_" if "v64" in OPS.get(key,()) else "rl_"
        return prefix + key + "(" + ",".join(values) + ")"
    if key=="wide" and not args:
        return "RV_FAST"
    if key == "option" and len(args)==1:
        return options(literal(args[0],str))
    if key == "lanes" and len(args) in (1,2):
        pattern = bytes.fromhex(literal(args[0],str))
        step = literal(args[1],int) if len(args)==2 else 0
        if not 1<=len(pattern)<=64:
            raise ValueError("Hex pattern must hold 1..64 bytes.")
        data = [(pattern[i%len(pattern)]+step*(i//len(pattern)))&255 for i in range(64)]
    elif key == "ascii64" and len(args)==1:
        data = literal(args[0],str).encode("ascii")
        if len(data)!=64:
            raise ValueError("ascii64 takes exactly 64 bytes.")
    elif key in ("inverse","lookup") and len(args)==2:
        alphabet = literal(args[0],str).encode("ascii")
        if len(set(alphabet))!=len(alphabet):
            raise ValueError("Expected unique ASCII bytes.")
        table = [alphabet.find(bytes([i])) & 255 for i in range(256)]
        if key=="lookup":
            index = lower.expr(args[1],"u8")
            k = bytes(table)
            if k not in lower.tables:
                lower.tables[k] = "lut_" + str(len(lower.tables))
            return lower.tables[k] + "[" + index + "]"
        offset = literal(args[1],int)
        if not 0<=offset<=192:
            raise ValueError("Invalid inverse table offset.")
        data = table[offset:offset+64]
    else:
        raise ValueError(f"Incorrect arguments to {key}.")
    return "RV_CONST(" + ",".join(map(str,data)) + ")"
