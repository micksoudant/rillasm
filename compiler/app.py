"""Application grammar. Parse expressions here, delegate ABI/type checking to C11."""
import json
import re

import emit
from core import Error, IDENT, NUMBER, LEVELS

TYPES = {**emit.TYPES, **{f"i{w}": f"int{w}_t" for w in (8,16,32,64)},
         "str":"ra_str", "char":"char"}
OPS = ["= += -= *= /= %= |= ^= &= >>= <<=", "?", "||", "&&", *LEVELS]
POWER = {op:i for i,group in enumerate(OPS,1) for op in group.split()}
TOKEN = re.compile(
    rf'''[ \t\r\n]+|//[^\n]*|"(?:[^"\\\r\n]|\\[^\n\r])*"|'(?:[^'\\\r\n]|\\[^\n\r])'|'''
    rf'''{IDENT}|(?:{NUMBER})[uU]?|\.\.\.|->|\+\+|--|>>=?|<<=?|&&|\|\||'''
    r'''[=<>!+*/%&|^-]=|[{}()\[\],.;:?+*/%&|^~!<>=-]''')
RESERVED = set("""rec type callback enum host pub keep return for while switch case default
if else break continue sizeof const static typedef union struct void volatile goto do
asm extern inline restrict auto register signed unsigned short long float double int
_Bool _Alignof _Alignas _Atomic _Generic _Noreturn _Static_assert _Thread_local
""".split())


class Parser:
    def __init__(self, path, text, types):
        self.path, self.types = path, types
        text = text.replace("\r\n","\n").replace("\r","\n")
        self.tokens = []
        self.i = 0
        pos, line, start = 0, 1, 0
        while pos < len(text):
            m = TOKEN.match(text,pos)
            if not m or '\0' in m[0]:
                self.i = len(self.tokens)
                self.tokens.append((text[pos],line,pos-start+1))
                self.fail("Invalid token.")
            word = m[0]
            if not word.isspace() and not word.startswith("//"):
                self.tokens.append((word,line,pos-start+1))
            if "\n" in word:
                line += word.count("\n")
                start = pos + word.rindex("\n")+1
            pos = m.end()
        self.tokens.extend([("",line,pos-start+1)]*2)

    def fail(self,message):
        _,line,col = self.tokens[self.i]
        exc = Error("E_APP",message,line,col)
        exc.file = self.path
        raise exc

    def mark(self):
        return f'\n#line {self.tokens[self.i][1]} {json.dumps(self.path)}\n'

    def peek(self,n=0):
        return self.tokens[self.i+n][0]

    def take(self):
        t = self.peek()
        if not t:
            self.fail("Unexpected end of application.")
        self.i += 1
        return t

    def eat(self,t):
        if self.peek()!=t:
            return False
        self.i += 1
        return True

    def need(self,t):
        if not self.eat(t):
            self.fail(f"Expected {t!r}, found {self.peek() or 'end of file'!r}.")

    def ident(self):
        t = self.peek()
        if (not re.fullmatch(IDENT,t) or t in RESERVED or t in self.types or
                t.startswith(("__","ra_","rillpriv_"))):
            self.fail(f"Expected name, found {t!r}.")
        return self.take()

    def typ(self):
        if self.peek() not in self.types:
            self.fail("Expected type.")
        t = self.types[self.take()]
        while self.eat("*"):
            t += "*"
        return t

    def init(self):
        if not self.eat("{"):
            return self.expr()
        items = []
        while not self.eat("}"):
            key = ""
            if self.eat("."):
                key = "."+self.ident()+"="
                self.need("=")
            items.append(key+self.init())
            if not self.eat(","):
                self.need("}")
                break
        return "{"+(",".join(items) or "0")+"}"

    def atom(self):
        t = self.peek()
        if self.eat("sizeof"):
            return "sizeof("+self.ident()+")"
        if t in ("!","~","-","+","&","*","++","--"):
            return "("+self.take()+" "+self.atom()+")"
        if self.eat("("):
            val = "("+self.expr()+")"
            self.need(")")
        elif t in self.types:
            typ = self.typ()
            if self.eat("["):
                self.need("]")
                typ += "[]"
            if self.peek()=="{":
                val = "(("+typ+")"+self.init()+")"
            else:
                self.need("(")
                val = "(("+typ+")("+self.expr()+"))"
                self.need(")")
        elif t and (t[0].isdigit() or t[0] in "\"'" or (t[0]=="." and len(t)>1)):
            if re.fullmatch(r"(?:[0-9]+|0[xX][a-fA-F0-9]+|0[bB][01]+)[uU]?",t):
                raw = t.rstrip("uU")
                base = 0 if raw[:2].lower() in ("0x","0b") else 10
                if len(raw)>128 or int(raw,base)>2**64-1:
                    self.fail("Integer literal exceeds the 64-bit range.")
            val = self.take()
            if re.fullmatch(r"0[0-9]+[uU]?",val):
                val = (val.rstrip('uU').lstrip("0") or "0")+("u" if val[-1] in "uU" else "")
        else:
            val = self.ident()
        while True:
            if self.eat("("):
                args = []
                if not self.eat(")"):
                    while True:
                        args.append(self.expr())
                        if not self.eat(","):
                            break
                    self.need(")")
                val += "("+",".join(args)+")"
            elif self.eat("["):
                val += "["+self.expr()+"]"
                self.need("]")
            elif self.peek() in (".","->"):
                val += self.take()+self.ident()
            elif self.peek() in ("++","--"):
                val = "("+val+self.take()+")"
            else:
                return val

    def expr(self,minimum=1):
        left = self.atom()
        compared = False
        while (prec:=POWER.get(self.peek(),0))>=minimum:
            if prec==POWER["=="]:
                if compared:
                    self.fail("Parenthesize consecutive comparisons.")
                compared = True
            op = self.take()
            if op=="?":
                yes = self.expr()
                self.need(":")
                left = f"({left}?{yes}:{self.expr(prec)})"
            else:
                rhs = self.expr(prec if prec==1 else prec+1)
                left = f"({left} {op} {rhs})"
        return left

    def variables(self,storage=""):
        typ = self.typ()
        decls = []
        while True:
            decl = self.ident()
            while self.eat("["):
                decl += "["+("" if self.peek()=="]" else self.expr())+"]"
                self.need("]")
            if self.eat("="):
                decl += "="+self.init()
            decls.append(storage+typ+" "+decl+";")
            if not self.eat(","):
                break
        self.need(";")
        return "".join(decls)

    def block(self):
        self.need("{")
        out = ["{"]
        while not self.eat("}"):
            out.append(self.mark()+self.statement())
        return "".join(out)+"}"

    def body(self):
        if self.peek()=="{":
            return self.block()
        return "{"+self.statement()+"}"

    def statement(self):
        t = self.peek()
        if t=="{":
            return self.block()
        if t in self.types or t=="keep":
            return self.variables("static " if self.eat("keep") else "")
        if t in ("return","break","continue"):
            out = self.take()
            if t=="return" and self.peek()!=";":
                out += " "+self.expr()
            self.need(";")
            return out+";"
        if t in ("if","while","switch"):
            keyword = self.take()
            self.need("(")
            cond = self.expr()
            self.need(")")
            if t!="switch":
                cond = "0!=("+cond+")"
            out = keyword+"("+cond+")"+self.body()
            if t=="if" and self.eat("else"):
                out += "else"+self.body()
            return out
        if self.eat("case"):
            value = self.expr()
            self.need(":")
            return "case "+value+":;"
        if self.eat("default"):
            self.need(":")
            return "default:;"
        if self.eat("for"):
            if self.eat("("):
                if self.peek() in self.types:
                    init = self.variables()
                    if init.count(";")!=1:
                        self.fail("Loop initializer declares one variable.")
                else:
                    init = (self.expr() if self.peek()!=";" else "")+";"
                    self.need(";")
                cond = self.expr()
                self.need(";")
                step = self.expr()
                self.need(")")
                return "for("+init+cond+";"+step+")"+self.body()
            var = self.ident()
            start = self.expr() if self.eat("=") else "0"
            self.need(":")
            end = self.expr()
            # Evaluate once, in source order, before the loop variable shadows outer names.
            return ("{int32_t ra_first="+start+";int32_t ra_end="+end+";"
                    +f"for(int32_t {var}=ra_first;{var}<ra_end;++{var})"+self.block()+"}")
        value = self.expr()
        self.need(";")
        return value+";"

    def function(self,mode):
        name = self.ident()
        self.need("(")
        args, typ = [], None
        if not self.eat(")"):
            while True:
                if mode=="host" and args and self.eat("..."):
                    args.append("...")
                    break
                if typ is None or self.peek() in self.types:
                    typ = self.typ()
                args.append(typ+" "+self.ident())
                if not self.eat(","):
                    break
            self.need(")")
        result = self.typ() if self.eat(":") else "void"
        prefix = {"host":"extern ","pub":"","callback":"typedef ","":"static "}[mode]
        if mode=="callback":
            self.types[name] = name
            name = "(*"+name+")"
        sig = prefix+result+" "+name+"("+(",".join(args) or "void")+")"
        if mode in ("host","callback"):
            self.need(";")
            return sig+";",""
        if self.eat("="):
            value = self.expr()
            self.need(";")
            body = "{return "+value+";}"
        else:
            body = self.block()
        return sig+";",sig+body

    def unit(self,decls,protos,bodies):
        while self.peek():
            mark = self.mark()
            if self.eat("rec"):
                name = self.ident()
                self.need("{")
                if self.peek()=="}":
                    self.fail("A record needs fields.")
                fields = []
                while not self.eat("}"):
                    fields.append(self.variables())
                self.types[name] = name
                decls.append(mark+"typedef struct {"+"".join(fields)+"} "+name+";")
            elif self.eat("type"):
                name = self.ident()
                self.need("=")
                typ = self.typ()
                self.need(";")
                self.types[name] = name
                decls.append(mark+"typedef "+typ+" "+name+";")
            elif self.eat("enum"):
                self.need("{")
                names = []
                while True:
                    name = self.ident()
                    names.append(name+("="+self.expr() if self.eat("=") else ""))
                    if not self.eat(","):
                        break
                self.need("}")
                decls.append(mark+"enum {"+",".join(names)+"};")
            elif self.peek() in self.types:
                bodies.append(mark+self.variables("static "))
            else:
                mode = self.take() if self.peek() in ("host","pub","callback") else ""
                proto,body = self.function(mode)
                (decls if mode=="callback" else protos).append(mark+proto)
                if body:
                    bodies.append(mark+body)


def translate(units,kernels):
    types = TYPES.copy()
    decls = ["#include <stdint.h>\ntypedef const char *ra_str;"]
    protos, bodies = [], []
    for fn in kernels:
        decls.append("static inline "+emit.definition(fn,"rillpriv_"))
        if not fn.output:
            args = [f"{emit.TYPES[fn.width]} a{i}" for i in range(len(fn.params))]
            values = [("&" if p.role=="in" else "")+f"a{i}" for i,p in enumerate(fn.params)]
            decls.append(f"static inline {emit.TYPES[fn.lane.width]} one_{fn.name}("
                         +",".join(args)+"){return "+fn.symbol+"("+",".join(values)+",1);}")
    for path,text in units:
        Parser(path,text,types).unit(decls,protos,bodies)
    if not bodies:
        raise Error("E_APP","An application needs a definition.")
    return "\n".join(decls+protos+bodies)+"\n"
