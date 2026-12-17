"""Experimental ordered kernel grammar. Emit checked 1.1 source, never evaluate it."""
import keyword
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"skills/rillasm/scripts"))
import build
from language import Error, parse, RESERVED

IDENT = r"[A-Za-z_][A-Za-z_0-9]*"
DECL = re.compile(rf"[ \t]*({IDENT})[ \t]+([a-z]+)[ \t]*(:=|=)")
NAMED = re.compile(rf"[ \t]*({IDENT})[ \t]*\(([^()]*)\)[ \t]*:[ \t]*({IDENT})[ \t]*(:=|=)")
ARG = re.compile(rf"[ \t]*([!$]?)({IDENT})[ \t]*")
WIDTHS = ("u8","u16","u32","u64","f32","f64")
NUMBER = r"0[xX][0-9a-fA-F]+|0[bB][01]+|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
TOKEN = re.compile(rf"[ \t]+|{IDENT}|{NUMBER}|<<|>>|<=|>=|==|!=|.")
# Preserve RillASM precedence, including bitwise operators above comparisons.
LEVELS = ("== != < <= > >=", "|", "^", "&", "<< >>", "+ -", "*")
POWER = {op:i for i,group in enumerate(LEVELS,1) for op in group.split()}
SELECT_HINT = "Use one unsigned comparison before ?. For a flag use x!=0?x:0."


def fail(line, offset, code, message, hint=""):
    err = Error(None, code, message, hint)
    err.info.update(line=line, end_line=line, column=offset+1, end_column=offset+2)
    raise err


class Expression:
    """Precedence climbing, with a right-associative select below all binary operators."""

    def __init__(self, line, text, start, roles, width="u32"):
        self.line, self.roles, self.width = line, frozenset(roles), width
        self.tokens = ((m[0],m.start()) for m in TOKEN.finditer(text,start)
                       if m[0][0] not in " \t")
        self.end = len(text)
        self.advance()

    def advance(self):
        self.token, self.pos = next(self.tokens, ("",self.end))

    def error(self, message):
        fail(self.line, self.pos, "E_EXPR", message)

    def require(self, token):
        if self.token != token:
            self.error(f"Expected {token!r}.")
        self.advance()

    def number(self, token):
        floating = self.width.startswith("f")
        base = {"0x":16,"0b":2}.get(token[:2].lower(),10)
        if base==10 and not token.isdecimal():
            if not floating:
                self.error(f"Expected an unsigned integer for {self.width}.")
            limit = 3.4028234663852886e38 if self.width=="f32" else sys.float_info.max
            if float(token)>limit:
                fail(self.line,self.pos,"E_LITERAL",f"Literal does not fit {self.width}.")
            return token
        digits = (token if base==10 else token[2:]).lstrip("0") or "0"
        bits = int(self.width[1:])
        limit = (1 << bits)-1 if not floating else int(3.4028234663852886e38 if bits==32 else sys.float_info.max)
        # Bound digits before integer conversion, including on older Python versions.
        if len(digits)>limit.bit_length() or int(digits,base)>limit:
            self.error(f"Literal does not fit {self.width}.")
        return str(int(digits,base))

    def expression(self, minimum=0):
        """Return precedence-preserving 1.1 text and whether the root is a comparison."""
        left = self.token
        comparison = False
        if left == "(":
            self.advance()
            left, comparison = self.expression()
            self.require(")")
            left = f"({left})"
        elif left and (left[0].isdigit() or (left.startswith(".") and len(left)>1)):
            left = self.number(left)
            self.advance()
        elif left.isidentifier():
            if left not in self.roles:
                fail(self.line,self.pos,"E_INPUT",f"Undeclared input {left!r}.",
                     "Use only readable inputs. Output buffers are write-only.")
            self.advance()
        else:
            self.error("Expected an input, literal or parenthesized expression.")

        seen_compare = False
        while self.token in POWER and POWER[self.token]>=minimum:
            op = self.token
            if self.width.startswith("f") and op not in ("+","-","*"):
                self.error(f"{self.width} kernels support only + - *.")
            power = POWER[op]
            if power==1:
                if seen_compare:
                    self.error("Chained comparison. Parenthesize each comparison separately.")
                seen_compare = True
            self.advance()
            right,_ = self.expression(power+1)
            # Binary precedence and associativity match 1.1. Preserve authored
            # groups, but avoid nesting once per term on flat chains.
            left = f"{left}{op}{right}"
            comparison = power==1
        if minimum==0 and self.token=="?":
            if not comparison:
                fail(self.line,self.pos,"E_SELECT","Invalid select condition.",SELECT_HINT)
            self.advance()
            yes,_ = self.expression()
            self.require(":")
            no,_ = self.expression()
            return f"({yes} if {left} else {no})",False
        return left,comparison

    def read(self):
        try:
            result,_ = self.expression()
        except RecursionError:
            self.error("Expression nested too deeply.")
        if self.token:
            self.error(f"Unexpected token {self.token!r}.")
        return result


def identifier(name,line,pos):
    if keyword.iskeyword(name) or name in RESERVED or name=="__debug__":
        fail(line,pos,"E_NAME",f"Reserved identifier {name!r}.","Choose a fresh ASCII identifier.")


def signature(decl,line,named):
    """Return parameter types in ABI order, lane width and the output name."""
    args = {}
    if not named:
        _,roles,op = decl.groups()
        if roles=="k":
            fail(line,decl.start(2),"E_SIGNATURE","Declare at least one array input.")
        if op==":=":
            args["o"] = "Out:u32"
        for i,c in enumerate(roles):
            if c=="o" or c in args:
                fail(line,decl.start(2)+i,"E_SIGNATURE","Inputs must be unique. o is reserved for output.")
            args[c] = "u32" if c=="k" else "In:u32"
        return args,"u32","o" if op==":=" else ""

    _,fields,width,op = decl.groups()
    if width not in WIDTHS:
        fail(line,decl.start(3),"E_WIDTH","Expected one of "+", ".join(WIDTHS)+".")
    output = ""
    pos = decl.start(2)
    for field in fields.split(","):
        match = ARG.fullmatch(field)
        if not match:
            fail(line,pos,"E_SIGNATURE","Expected an input name, $scalar or !output.")
        mark,key = match.groups()
        identifier(key,line,pos+match.start(2))
        if key in args:
            fail(line,pos+match.start(2),"E_SIGNATURE",f"Duplicate parameter {key!r}.")
        if mark=="!":
            if output or op!=":=":
                fail(line,pos+match.start(1),"E_SIGNATURE","Only a map may declare one !output.")
            output = key
        args[key] = {"!":"Out:","$":"","":"In:"}[mark]+width
        pos += len(field)+1
    if op==":=" and not output:
        fail(line,decl.start(4),"E_SIGNATURE","A named map requires exactly one !output.")
    if not output and all(t==width for t in args.values()):
        fail(line,decl.start(2),"E_SIGNATURE","A sum requires an input array.")
    return args,width,output


def annotation(t):
    kind,sep,width = t.partition(":")
    return f"{kind}[{width}]" if sep else t


def compile_source(source):
    """Expand one declaration per line and check the whole library with RillASM."""
    result = []
    contracts = {}
    origins = {}
    for number,text in enumerate(source.replace("\r\n","\n").replace("\r","\n").split("\n"),1):
        bad = re.search(r"[^\t -~]",text)
        if bad:
            fail(number,bad.start(),"E_INPUT","Use ASCII and ordinary line endings.")
        if not text.strip():
            result.append("")
            continue
        decl = DECL.match(text)
        named = decl is None
        if named:
            decl = NAMED.match(text)
        if not decl:
            fail(number,0,"E_DECL","Expected a grouped or typed kernel.",
                 "Try dot xy=x*y or dot(left,right):u32=left*right.")
        name,pos = decl[1],decl.start(1)
        identifier(name,number,pos)
        if name=="main":
            fail(number,pos,"E_MAIN","Choose a kernel name other than main.",
                 "Call this library from a separate program.")
        if name in contracts:
            fail(number,pos,"E_DUP",f"Duplicate kernel {name!r}.")
        args,width,output = signature(decl,number,named)
        expr = Expression(number,text,decl.end(),args.keys()-{output},width).read()
        if named:
            params = ",".join(f"{key}:{annotation(t)}" for key,t in args.items())
            result.append("@kernel")
            origins[len(result)] = (number,pos)
            ret = "" if output else "->"+width
        else:
            params = ",".join("k:u32" if c=="k" else c for c in args)
            ret = ""
        body = f"store({output},{expr})" if output else f"return sum({expr})"
        result.append(f"def {name}({params}){ret}:{body}")
        origins[len(result)] = (number,pos)
        contracts[name] = (number,pos,args,output,"void" if output else width)
    expanded = "\n".join(result).rstrip()+"\n"
    try:
        funcs = parse(expanded)
    except RecursionError:
        raise Error(None,"E_EXPR","Expression exceeds the compiler nesting limit.") from None
    except Error as exc:
        if exc.info["code"]=="E_SYNTAX":
            exc.info["hint"]="Check kernel names or reduce expression nesting."
        # Typed expansion adds a decorator line. Anchor backend errors on the authored name.
        if exc.info["line"] in origins:
            number,pos = origins[exc.info["line"]]
            exc.info.update(line=number,end_line=number,column=pos+1,end_column=pos+2)
        raise
    for name,(number,pos,args,output,ret) in contracts.items():
        f = funcs[name]
        if (not f.kernel or list(f.args.items())!=list(args.items()) or
                f.output!=output or f.ret!=ret):
            fail(number,pos,"E_SIGNATURE","Expansion changed the kernel interface.")
        # Direct emission and --against report errors on this function node.
        f.node.lineno = f.node.end_lineno = number
        f.node.col_offset,f.node.end_col_offset = pos,pos+len(name)
    return expanded,funcs


HELP = """Experimental RillASM kernels
Usage: rill-k check|expand|header|c|asm FILE [options]
  FILE or - for stdin     -o FILE for output
  --against BASE.rk       require the same public signatures
  --json                  structured check and diagnostic output
  --target TARGET         c or asm, e.g. x86-64, avx2 or aarch64
  --backend auto|gcc|direct  --unroll 1|2|4|8  (asm only)
Grouped: dot xy=x*y   |   split xyk:=y>=k?y-x:x<<y   |   k scalar, o implicit output
Named: gain(!dst,src,$scale,$bias):u16:=src*scale+bias   |   energy(x,y):f32=x*y
"""
COMMANDS = ("check","expand","header","c","asm")
OPTIONS = {"--target":"target","--backend":"backend","--unroll":"unroll",
           "--against":"against","-o":"output","--output":"output"}


def arguments(argv):
    """Keep the one-shot compiler path free of argparse and JSON startup cost."""
    from types import SimpleNamespace
    def usage(message):
        raise Error(None,"E_USAGE",message,"See rill-k --help.")
    if len(argv)<2 or argv[0] not in COMMANDS:
        usage("Expected a command and file.")
    a = SimpleNamespace(command=argv[0],file=None,output=None,against=None,json=False,
                        target=None,backend=None,unroll=None)
    it = iter(argv[1:])
    for flag in it:
        if flag=="--json":
            a.json = True
        elif flag in OPTIONS:
            value = next(it,None)
            if not value or value.startswith("-"):
                usage(f"Expected a value for {flag}.")
            setattr(a,OPTIONS[flag],value)
        elif flag and (flag=="-" or not flag.startswith("-")) and a.file is None:
            a.file = flag
        else:
            usage(f"Unexpected argument {flag!r}.")
    if not a.file:
        usage("Expected a file or - for stdin.")
    if a.command!="asm" and (a.backend or a.unroll):
        usage("--backend and --unroll require asm.")
    if a.command not in ("c","asm") and a.target:
        usage("--target requires c or asm.")
    if a.target and a.target not in build.TARGET:
        usage("Unknown target. Choose "+", ".join(build.TARGET)+".")
    if a.backend and a.backend not in ("auto","gcc","direct"):
        usage("Choose auto, gcc or direct.")
    if a.unroll and a.unroll not in ("1","2","4","8"):
        usage("Choose unroll 1, 2, 4 or 8.")
    return a


def check_interface(funcs,baseline):
    # Parameter names distinguish same-typed inputs that have changed places.
    for name in sorted(funcs.keys() | baseline.keys()):
        old = baseline[name].proto() if name in baseline else None
        new = funcs[name].proto() if name in funcs else None
        if new!=old:
            node = funcs[name].node if new else None
            raise Error(node,"E_ABI",f"Changed kernel interface for {name}.",
                        f"Expected {old or 'no declaration'}. Got {new or 'no declaration'}.")


def main():
    argv = sys.argv[1:]
    if "-h" in argv or "--help" in argv:
        sys.stdout.write(HELP)
        return 0
    try:
        a = arguments(argv)
    except Error as exc:
        from rill import failure
        return failure(exc,"<cli>","--json" in argv)
    path = a.file
    try:
        inputs = [] if a.file=="-" else [a.file]
        if a.against:
            inputs.append(a.against)
        if a.output:
            from rill import protect
            protect(inputs,[a.output])
        src = sys.stdin.buffer.read().decode("utf-8") if a.file=="-" else Path(a.file).read_text(encoding="utf-8")
        expanded,funcs = compile_source(src)
        if a.against:
            path = a.against
            _,baseline = compile_source(Path(path).read_text(encoding="utf-8"))
            path = a.file
            check_interface(funcs,baseline)
        target = a.target or build.DEFAULT
        if a.command=="check":
            out = "ok\n"
            if a.json:
                import json
                out = json.dumps(dict(ok=True,abi={k:f.proto() for k,f in funcs.items()}))+"\n"
        elif a.command=="expand":
            out = expanded
        elif a.command=="header":
            out = build.header(funcs)
        elif a.command=="c":
            out = build.c_source(funcs,target=target)
        else:
            out = build.assemble(funcs,a.backend or "auto",target,int(a.unroll or 4))[0]
        if a.output:
            Path(a.output).write_text(out,encoding="utf-8")
        else:
            sys.stdout.write(out)
        return 0
    except (Error,OSError,UnicodeError,ValueError,RecursionError) as exc:
        from rill import failure
        return failure(exc if isinstance(exc,Error) else Error(None,"E_INPUT",str(exc)),path,a.json)


if __name__=="__main__":
    sys.exit(main())
