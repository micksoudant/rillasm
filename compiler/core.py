"""RillASM 2.0. Parse .rk directly into typed, side-effect-free lane operations."""
from collections import namedtuple
import re
import sys

Lane = namedtuple("Lane", "kind width args value", defaults=((), None))
Param = namedtuple("Param", "name role")


class Kernel(namedtuple("Kernel", "name line width params output lane")):
    __slots__ = ()

    @property
    def symbol(self):
        return "rill_" + self.name

    @property
    def signature(self):
        return self.width, self.params, self.output, self.lane.width


class Error(Exception):
    def __init__(self, code, message, line=1, column=1, hint=""):
        super().__init__(message)
        self.code, self.line, self.column, self.hint = code, line, column, hint


IDENT = r"[A-Za-z_][A-Za-z_0-9]*"
DECL = re.compile(rf"[ \t]*({IDENT})[ \t]+([a-z]+)[ \t]*(:=|=)")
NAMED = re.compile(rf"[ \t]*({IDENT})[ \t]*\(([^()]*)\)[ \t]*:[ \t]*({IDENT})"
                   rf"(?:[ \t]*->[ \t]*({IDENT}))?[ \t]*(:=|=)")
STREAM = re.compile(r"[ \t]*(:=|u64[ \t]*=)")
ARG = re.compile(rf"[ \t]*([!$]?)({IDENT})[ \t]*")
WIDTHS = ("u8","u16","u32","u64","f32","f64")
NUMBER = r"0[xX][0-9a-fA-F]+|0[bB][01]+|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
TOKEN = re.compile(rf"[ \t]+|{IDENT}|{NUMBER}|<<|>>|<=|>=|==|!=|.")
# Bitwise operators bind more tightly than comparisons.
LEVELS = ("== != < <= > >=", "|", "^", "&", "<< >>", "+ -", "* / %")
POWER = {op:i for i,group in enumerate(LEVELS,1) for op in group.split()}
INVERSE = {"==":"!=","!=":"==","<":">=",">=":"<",">":"<=","<=":">"}
SELECT_HINT = "Use one unsigned comparison before ?. For a flag use x!=0?x:0."


def fail(line, offset, code, message, hint=""):
    raise Error(code, message, line, offset+1, hint)


class Expression:
    """Precedence climbing, with a right-associative select below all binary operators."""

    def __init__(self, line, text, start, roles, width="u32"):
        self.line, self.width = line, width
        self.roles = {p.name for p in roles if p.role!="out"}
        self.scalars = {p.name for p in roles if p.role=="scalar"}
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
        t = self.width
        floating = t.startswith("f")
        base = {"0x":16,"0b":2}.get(token[:2].lower(),10)
        if base == 10 and not token.isdecimal():
            if not floating:
                self.error(f"Expected an unsigned integer for {t}.")
            value = float(token)
        else:
            digits = (token if base == 10 else token[2:]).lstrip("0") or "0"
            if len(digits) > 1024:
                self.error(f"Literal does not fit {t}.")
            value = int(digits,base)
        if floating:
            limit = 3.4028234663852886e38 if t=="f32" else sys.float_info.max
            # Decimal input may round down to the maximum during binary64 conversion.
            if isinstance(value,float) and value==limit:
                from decimal import Decimal
                if Decimal(token)>int(limit):
                    self.error(f"Literal does not fit {t}.")
            if value > limit:
                self.error(f"Literal does not fit {t}.")
            value = float(value)
            if t=="f32":
                import struct
                value = struct.unpack("f",struct.pack("f",value))[0]
        elif value >= 1 << int(t[1:]):
            self.error(f"Literal does not fit {t}.")
        return Lane("const",t,value=value)

    def expression(self, minimum=0, depth=0):
        if depth > 96:
            self.error("Expression nesting exceeds 96 levels.")
        token = self.token
        t = self.width
        if token == "(":
            self.advance()
            left = self.expression(0,depth+1)
            self.require(")")
        elif token and (token[0].isdigit() or (token.startswith(".") and len(token)>1)):
            left = self.number(token)
            self.advance()
        elif token.isidentifier():
            pos = self.pos
            self.advance()
            if token in ("min","max") and self.token=="(":
                if not t.startswith("u"):
                    fail(self.line,pos,"E_EXPR","min and max require unsigned inputs.")
                self.advance()
                a = self.expression(0,depth+1)
                self.require(",")
                b = self.expression(0,depth+1)
                self.require(")")
                left = Lane(token,t,(a,b))
            else:
                if token not in self.roles:
                    fail(self.line,pos,"E_INPUT",f"Undeclared input {token!r}.",
                         "Use a declared input. Output buffers are write-only.")
                left = Lane("scalar" if token in self.scalars else "load",t,value=token)
        else:
            self.error("Expected an input, literal or parenthesized expression.")

        seen_compare = False
        while self.token in POWER and POWER[self.token]>=minimum:
            op = self.token
            if t.startswith("f") and op not in ("+","-","*"):
                self.error(f"{t} supports only + - *.")
            power = POWER[op]
            if power==1:
                if seen_compare:
                    self.error("Parenthesize each comparison separately.")
                seen_compare = True
            self.advance()
            pos = self.pos
            right = self.expression(power+1,depth+1)
            if op in ("/","%"):
                if right.kind!="const" or right.value==0:
                    fail(self.line,pos,"E_DIVISOR","Use a nonzero unsigned literal divisor.")
                if right.value & (right.value-1)==0:
                    bits = right.value.bit_length()-1
                    op,operand = (">>",bits) if op=="/" else ("&",right.value-1)
                    right = Lane("const",t,value=operand)
            left = Lane(op,t,(left,right))
        if minimum==0 and self.token=="?":
            if POWER.get(left.kind)!=1:
                fail(self.line,self.pos,"E_SELECT","Invalid select condition.",SELECT_HINT)
            self.advance()
            yes = self.expression(0,depth+1)
            self.require(":")
            no = self.expression(0,depth+1)
            return Lane("select",t,(left,yes,no))
        return left

    def read(self):
        result = self.expression()
        if self.token:
            self.error(f"Unexpected token {self.token!r}.")
        return result


def folded(op, t, x, y):
    """Evaluate unsigned constant children with lane-width wrap and masked shifts."""
    import operator
    width = int(t[1:])
    if op in ("<<",">>"):
        y &= width-1
    operation = {
        "min":min, "max":max, "+":operator.add, "-":operator.sub, "*":operator.mul, "/":operator.floordiv,
        "%":operator.mod, "&":operator.and_, "|":operator.or_, "^":operator.xor,
        "<<":operator.lshift, ">>":operator.rshift, "==":operator.eq, "!=":operator.ne,
        "<":operator.lt, ">":operator.gt, "<=":operator.le, ">=":operator.ge,
    }[op]
    return Lane("const",t,value=operation(x,y) & ((1<<width)-1))


def upper_bound(x,input_type):
    # Inputs are zero-extended before arithmetic. Products can still wrap.
    full = (1<<int(x.width[1:]))-1
    if input_type!=x.width:
        high = (1<<int(input_type[1:]))-1
        if x.kind in ("load","scalar"):
            return high
        if x.kind=="*" and all(y.kind in ("load","scalar") for y in x.args):
            return min(full,high*high)
    return full


def extrema(op,t,a,b,input_type):
    if a==b:
        return a
    if a.kind=="const":
        a,b = b,a
    if b.kind=="const":
        if b.value==0:
            return b if op=="min" else a
        if b.value>=upper_bound(a,input_type):
            return a if op=="min" else b
    return Lane(op,t,(a,b))


def simplify(node, line, input_type, depth=0):
    """Only apply identities after both branches and all operands have passed checks."""
    if depth>256:
        raise Error("E_EXPR","Operation depth exceeds 256.",line)
    if not node.args:
        return node
    args = tuple(simplify(x,line,input_type,depth+1) for x in node.args)
    op,t = node.kind,node.width
    if t.startswith("u"):
        a,b = args[:2]
        if op=="select":
            if a.kind=="const":
                return b if a.value else args[2]
            if b==args[2]:
                return b
            if b.kind==args[2].kind=="const":
                if (b.value,args[2].value)==(1,0):
                    return a
                if (b.value,args[2].value)==(0,1):
                    return Lane(INVERSE[a.kind],t,a.args)
        elif a.kind==b.kind=="const":
            return folded(op,t,a.value,b.value)
        if op=="-" and b.kind=="const" and b.value==0:
            return a
        if op=="&":
            x,mask = (b,a) if a.kind=="const" else (a,b)
            # Every bit up to the bound must survive, even when the bound
            # itself has holes (e.g. 255*255 == 0xfe01).
            if mask.kind=="const":
                bits = (1<<upper_bound(x,input_type).bit_length())-1
                if mask.value & bits == bits:
                    return x
        if op in ("==","!=") and input_type!=t:
            test,c = (b,a) if a.kind=="const" else (a,b)
            if test.kind=="&" and c.kind=="const":
                x,mask = test.args
                if x.kind=="const":
                    x,mask = mask,x
                # The top input bit is set iff the widened input reaches its value.
                high = 1<<(int(input_type[1:])-1)
                if (x.kind in ("load","scalar") and mask.kind=="const" and
                        mask.value==high and c.value in (0,high)):
                    positive = (op=="==") == (c.value==high)
                    return Lane(">=" if positive else "<",t,(x,mask))
        # /1 already lowers to >>0. Mask by the computation width, even
        # when the input is narrower (e.g. u8->u64 keeps x<<8).
        if op in ("<<",">>") and b.kind=="const" and (b.value & (int(t[1:])-1))==0:
            return a
        if op in ("min","max"):
            return extrema(op,t,a,b,input_type)
        # Unsigned arithmetic is modular, so subtraction can cancel either addend.
        if op=="-" and a.kind=="+":
            if a.args[0]==b:
                return a.args[1]
            if a.args[1]==b:
                return a.args[0]
        if op == "select" and a.kind in ("<","<=",">",">="):
            small,large = a.args if a.kind[0]=="<" else a.args[::-1]
            if args[1:]==(small,large):
                return extrema("min",t,small,large,input_type)
            if args[1:]==(large,small):
                return extrema("max",t,large,small,input_type)
        for c,x in ((a,b),(b,a)):
            if c.kind=="const" and c.value==0:
                if op in ("&","*"):
                    return c
                if op in ("+","^","|"):
                    return x
            if c.kind=="const" and c.value==1 and op=="*":
                return x
        if op in ("^","-") and a==b:
            return Lane("const",t,value=0)
    return Lane(op,t,args)


def signature(match, line, named):
    params = {}
    output = ""
    wider = None
    if named:
        _,fields,width,wider,op = match.groups()
        if width not in WIDTHS:
            fail(line,match.start(3),"E_WIDTH","Expected "+", ".join(WIDTHS)+".")
        if wider and (op!="=" or not width.startswith("u") or wider not in WIDTHS
                      or not wider.startswith("u") or int(wider[1:])<=int(width[1:])):
            fail(line,match.start(4),"E_WIDTH","Use a strictly wider unsigned type on a sum.")
        pos = match.start(2)
        for field in fields.split(","):
            arg = ARG.fullmatch(field)
            if not arg:
                fail(line,pos,"E_SIGNATURE","Expected an input name, $scalar or !output.")
            mark,name = arg.groups()
            if name in params:
                fail(line,pos+arg.start(2),"E_SIGNATURE",f"Duplicate parameter {name!r}.")
            if mark=="!":
                if output or op!=":=":
                    fail(line,pos+arg.start(1),"E_SIGNATURE","Only a map may declare one !output.")
                output = name
            params[name] = {"!":"out","$":"scalar","":"in"}[mark]
            pos += len(field)+1
        if op==":=" and not output:
            fail(line,match.start(5),"E_SIGNATURE","A map requires exactly one !output.")
    else:
        _,letters,op = match.groups()
        width = "u32"
        if op==":=":
            output = "o"
            params["o"] = "out"
        for i,c in enumerate(letters):
            if c=="o" or c in params:
                fail(line,match.start(2)+i,"E_SIGNATURE","Inputs must be unique. o is reserved for output.")
            params[c] = "scalar" if c=="k" else "in"
    if "in" not in params.values() and (not named or not output):
        fail(line,match.start(2),"E_SIGNATURE","Declare at least one array input.")
    return tuple(Param(name,role) for name,role in params.items()),width,output,wider or width


def parse(source):
    funcs = {}
    for number,text in enumerate(source.replace("\r\n","\n").replace("\r","\n").split("\n"),1):
        bad = re.search(r"[^\t -~]",text)
        if bad:
            fail(number,bad.start(),"E_INPUT","Use ASCII and ordinary line endings.")
        if not text.strip():
            continue
        stream = STREAM.match(text)
        if stream:
            if "main" in funcs:
                fail(number,stream.start(1),"E_DUP","Duplicate main.")
            mapping = stream[1]==":="
            params = (Param("x","in"),Param("out","out")) if mapping else (Param("x","in"),)
            raw = Expression(number,text,stream.end(),params,"u8" if mapping else "u64").read()
            funcs["main"] = Kernel("main",number,"u8",params,"out" if mapping else "",simplify(raw,number,"u8"))
            continue
        decl = DECL.match(text)
        named = decl is None
        if named:
            decl = NAMED.match(text)
        if not decl:
            fail(number,0,"E_DECL","Expected a grouped or typed declaration.",
                 "Try dot xy=x*y or gain(src,!dst,$k):u16:=src*k.")
        name = decl[1]
        if name in funcs:
            fail(number,decl.start(1),"E_DUP",f"Duplicate kernel {name!r}.")
        params,width,output,compute = signature(decl,number,named)
        if name=="main":
            roles = [p.role for p in params]
            if width!="u8" or (compute,roles) not in (("u8",["in","out"]),("u64",["in"])):
                fail(number,decl.start(1),"E_MAIN","Use main(src,!dst):u8:=EXPR or main(src):u8->u64=EXPR.")
        raw = Expression(number,text,decl.end(),params,compute).read()
        funcs[name] = Kernel(name,number,width,params,output,simplify(raw,number,width))
    if not funcs:
        raise Error("E_EMPTY","Expected at least one declaration.")
    return list(funcs.values())
