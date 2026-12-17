"""Experimental ordered u32 kernel grammar. Emit checked 1.1 source, never evaluate it."""
import keyword
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"skills/rillasm/scripts"))
import build
from language import Error, parse
from rill import BACKENDS, UNROLL, failure, protect

DECL = re.compile(r"[ \t]*([A-Za-z_][A-Za-z_0-9]*)[ \t]+([a-z]+)[ \t]*(:=|=)")
TOKEN = re.compile(r"[ \t]+|[a-zA-Z_][a-zA-Z_0-9]*|[0-9]+|<<|>>|<=|>=|==|!=|.")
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

    def __init__(self, line, text, start, roles):
        self.line, self.roles = line, roles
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

    def expression(self, minimum=0):
        """Return precedence-preserving 1.1 text and whether the root is a comparison."""
        left = self.token
        comparison = False
        if left == "(":
            self.advance()
            left, comparison = self.expression()
            self.require(")")
            left = f"({left})"
        elif left.isdecimal():
            left = left.lstrip("0") or "0"
            if len(left)>10 or int(left)>4294967295:
                self.error("Expected a u32 literal (0..4294967295).")
            self.advance()
        elif left.isidentifier():
            if len(left)!=1 or left not in self.roles:
                fail(self.line,self.pos,"E_INPUT",f"Undeclared input {left!r}.",
                     f"Use only the declared letters {self.roles}.")
            self.advance()
        else:
            self.error("Expected an input, decimal u32 or parenthesized expression.")

        seen_compare = False
        while self.token in POWER and POWER[self.token]>=minimum:
            op = self.token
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


def compile_source(source):
    """Expand one declaration per line and check the whole library with RillASM."""
    result = []
    contracts = {}
    for number,text in enumerate(source.replace("\r\n","\n").replace("\r","\n").split("\n"),1):
        bad = re.search(r"[^\t -~]",text)
        if bad:
            fail(number,bad.start(),"E_INPUT","Use ASCII and ordinary line endings.")
        if not text.strip():
            result.append("")
            continue
        decl = DECL.match(text)
        if not decl:
            fail(number,0,"E_DECL","Expected name inputs=expr or name inputs:=expr.",
                 "Example: split xyk:=y>=k?y-x:x<<y")
        name,roles,op = decl.groups()
        if keyword.iskeyword(name):
            fail(number,decl.start(1),"E_NAME",f"Reserved kernel name {name!r}.",
                 "Choose a non-keyword ASCII identifier.")
        if name=="main":
            fail(number,decl.start(1),"E_MAIN","Choose a kernel name other than main.",
                 "Call this library from a separate program.")
        if name in contracts:
            fail(number,decl.start(1),"E_DUP",f"Duplicate kernel {name!r}.")
        if roles=="k":
            fail(number,decl.start(2),"E_SIGNATURE","Declare at least one array input.")
        args = {"o":"Out:u32"} if op==":=" else {}
        for i,c in enumerate(roles):
            if c=="o" or c in args:
                fail(number,decl.start(2)+i,"E_SIGNATURE","Inputs must be unique. o is reserved for output.")
            args[c] = "u32" if c=="k" else "In:u32"
        expr = Expression(number,text,decl.end(),roles).read()
        params = ",".join("k:u32" if c=="k" else c for c in args)
        body = f"store(o,{expr})" if op==":=" else f"return sum({expr})"
        result.append(f"def {name}({params}):{body}")
        contracts[name] = (number,decl.start(1),args)
    expanded = "\n".join(result).rstrip()+"\n"
    try:
        funcs = parse(expanded)
    except RecursionError:
        raise Error(None,"E_EXPR","Expression exceeds the compiler nesting limit.") from None
    except Error as exc:
        if exc.info["code"]=="E_SYNTAX":
            exc.info["hint"]="Check kernel names or reduce expression nesting."
        # Compiler columns refer to the expansion. Anchor declaration errors on the original name.
        if 1<=exc.info["line"]<=len(result):
            col = next((pos for n,pos,_ in contracts.values() if n==exc.info["line"]),0)
            exc.info.update(column=col+1,end_column=col+2)
        raise
    for name,(number,pos,args) in contracts.items():
        f = funcs[name]
        if not f.kernel or list(f.args.items())!=list(args.items()) or f.output!=("o" if "o" in args else ""):
            fail(number,pos,"E_SIGNATURE","Expansion changed the kernel interface.")
    return expanded,funcs


HELP = """Experimental RillASM u32 kernels
Usage: rill-k check|expand|header|c|asm FILE [options]
  FILE or - for stdin     -o FILE for output
  --against BASE.rk       require the same public signatures
  --json                  structured check and diagnostic output
  --target TARGET         c or asm, e.g. x86-64, avx2 or aarch64
  --backend auto|gcc|direct  --unroll 1|2|4|8  (asm only)
dot xy=x*y   |   split xyk:=y>=k?y-x:x<<y   |   k scalar, o implicit map output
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
    if a.backend and a.backend not in BACKENDS:
        usage("Choose auto, gcc or direct.")
    if a.unroll and a.unroll not in tuple(map(str,UNROLL)):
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
        return failure(exc,"<cli>","--json" in argv)
    path = a.file
    try:
        inputs = [] if a.file=="-" else [a.file]
        if a.against:
            inputs.append(a.against)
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
        return failure(exc if isinstance(exc,Error) else Error(None,"E_INPUT",str(exc)),path,a.json)


if __name__=="__main__":
    sys.exit(main())
