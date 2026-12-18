"""Application grammar. Parse expressions here, delegate ABI/type checking to C11."""
import re

import emit
from core import Error, IDENT, NUMBER, LEVELS

TYPES = {**emit.TYPES, **{f"i{w}": f"int{w}_t" for w in (8,16,32,64)},
         "str":"ra_str", "char":"char"}
OPS = ["= += -= *= /= %= |= ^= &= >>= <<=", "?", "||", "&&", *LEVELS]
POWER = {op:i for i,group in enumerate(OPS,1) for op in group.split()}
INTEGER = re.compile(r"(?:[0-9]+|0[xX][a-fA-F0-9]+|0[bB][01]+)[uU]?")
TRIGRAPH = re.compile(r"\?\?[=/'()!<>-]")
BYTE_ESCAPE = re.compile(r"""\\(?:['"?\\abfnrtv]|[0-7]{1,3}|x[0-9a-fA-F]+)""")
# Match ordinary string contents in runs. Repeating a branch per byte
# builds a large backtracking stack on generated asset literals.
TOKEN = re.compile(
    rf'''[ \t\r\n]+|//[^\n]*|"[^"\\\r\n]*(?:\\[^\n\r][^"\\\r\n]*)*"|'(?:[^'\\\r\n]|\\[^\n\r])'|'''
    rf'''{IDENT}|(?:{NUMBER})[uU]?|\.\.\.|->|\+\+|--|>>=?|<<=?|&&|\|\||'''
    r'''[=<>!+*/%&|^-]=|[{}()\[\],.;:?+*/%&|^~!<>=-]''')
RESERVED = set("""rec type callback enum host pub keep return for while switch case default
if else break continue sizeof const static typedef union struct void volatile goto do
asm extern inline restrict auto register signed unsigned short long float double int
_Bool _Alignof _Alignas _Atomic _Generic _Noreturn _Static_assert _Thread_local
""".split())


class Symbols:
    """Ordered declarations shared by all files in one application."""
    def __init__(self):
        self.globals = {}
        self.unresolved = {}
        self.variables = set()
        self.constants = set()
        self.aliases = {}
        self.records = {}
        self.bad_size = None
        self.direct = {}
        self.callbacks = {}
        self.pending = None

    def finish(self):
        if self.bad_size:
            raise self.bad_size


class Parser:
    def __init__(self, path, text, types, symbols=None):
        self.path, self.types = path, types
        # C line directives need UTF-8 filenames. Fixed-width octal escapes
        # also protect quotes, controls, backslashes and trigraphs.
        self.quoted_path = '"'+''.join(
            f"\\{ord(c):03o}" if ord(c)<32 or c in '"?\\' else c for c in path)+'"'
        # Bindings hold (dimensions, record fields, callback type), or () to shadow.
        self.scopes = []
        self.symbols = symbols or Symbols()
        text = text.replace("\r\n","\n").replace("\r","\n")
        self.tokens = []
        self.i = 0
        self.effects = 0
        self.inside = False
        self.last_array = None
        self.last_braces = None
        pos, line, start = 0, 1, 0
        while pos < len(text):
            m = TOKEN.match(text,pos)
            word = m[0] if m else None
            if not word or '\0' in word:
                self.i = len(self.tokens)
                self.tokens.append((text[pos],line,pos-start+1))
                self.fail("Invalid token.")
            if word[0]=='"' and "??" in word and (tri:=TRIGRAPH.search(word)):
                self.i = len(self.tokens)
                self.tokens.append((tri[0],line,pos-start+tri.start()+1))
                self.fail("C11 trigraph in string.",hint="Escape a question mark with \\?.")
            if not word.isspace() and not word.startswith("//"):
                self.tokens.append((word,line,pos-start+1))
            if "\n" in word:
                line += word.count("\n")
                start = pos + word.rindex("\n")+1
            pos = m.end()
        self.tokens.extend([("",line,pos-start+1)]*2)

    def fail(self,message,at=None,hint=""):
        _,line,col = self.tokens[self.i if at is None else at]
        exc = Error("E_APP",message,line,col,hint)
        exc.file = self.path
        raise exc

    def mark(self):
        return f'\n#line {self.tokens[self.i][1]} {self.quoted_path}\n'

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

    def found(self):
        t = self.peek()
        return repr(t or "end of file") if len(t)<=128 else f"<{len(t)}-character token>"

    def need(self,t):
        if not self.eat(t):
            self.fail(f"Expected {t!r}, found {self.found()}.")

    def ident(self):
        t = self.peek()
        if (not re.fullmatch(IDENT,t) or t in RESERVED or t in self.types or
                t.startswith(("__","ra_","rillpriv_"))):
            self.fail(f"Expected name, found {self.found()}.")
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
        braced = True
        while not self.eat("}"):
            key = ""
            if self.eat("."):
                key = "."+self.ident()+"="
                self.need("=")
            braced = braced and self.peek()=="{"
            items.append(key+self.init())
            if not self.eat(","):
                self.need("}")
                break
        # An empty list lowers to {0}. Keep only the outer initializer's shape.
        self.last_braces = max(1,len(items)),braced
        return "{"+(",".join(items) or "0")+"}"

    def canonical(self,typ):
        base = typ.rstrip("*")
        return self.symbols.aliases.get(base,base)+typ[len(base):]

    def binding(self,typ,dims):
        # A pointer to a record adds an index step with no known bound.
        # Keep the declared dimensions first for arrays of pointers.
        typ = self.canonical(typ)
        base = typ.rstrip("*")
        fields = self.symbols.records.get(base)
        callback = base if base in self.symbols.callbacks else None
        if (fields or callback) and typ!=base:
            dims = dims+[None]*(len(typ)-len(base))
        return (dims,fields,callback) if dims or fields or callback else ()

    def inferred_length(self,typ,rank,start):
        typ = self.symbols.aliases.get(typ,typ)
        end = self.i
        count = None
        if self.tokens[start][0]=="{":
            count,braced = self.last_braces
            # With brace elision a single row or record can consume several items.
            if rank>1 or typ in self.symbols.records:
                return count if braced else None
            start += 1
            end -= 1
            if self.tokens[end-1][0]==",":
                end -= 1
        if rank==1 and typ in ("char","int8_t","uint8_t"):
            start,end = self.ungroup(start,end)
            word = self.tokens[start][0]
            if end==start+1 and word.startswith('"'):
                # Byte escapes contribute one byte each. Leave universal character
                # names and unknown escapes to C. Include the terminating zero.
                plain = BYTE_ESCAPE.sub("x",word[1:-1])
                return None if "\\" in plain else len(plain.encode("utf-8"))+1
        return count

    def reference(self,name,at):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        if name in self.symbols.globals:
            return self.symbols.globals[name][0]
        if name in self.symbols.constants:
            return ()
        if name not in self.symbols.unresolved:
            _,line,col = self.tokens[at]
            self.symbols.unresolved[name] = self.path,line,col
        return ()

    def declare(self,name,at,dims=(),function=False):
        if name in self.symbols.globals:
            _,first = self.symbols.globals[name]
            self.fail(f"Duplicate declaration of {name!r}.",at,
                      f"Keep one declaration. The first is at {first}.")
        _,row,column = self.tokens[at]
        location = f"{self.path}:{row}:{column}"
        if not function and name in self.symbols.unresolved:
            path,line,col = self.symbols.unresolved[name]
            exc = Error("E_APP",f"Global {name!r} used before its declaration.",line,col,
                        f"Move its declaration at {location} before this use.")
            exc.file = path
            raise exc
        self.symbols.globals[name] = dims,location
        if not function:
            self.symbols.variables.add(name)

    def ungroup(self,start,end):
        while end-start>=3 and self.tokens[start][0]=="(" and self.tokens[end-1][0]==")":
            start += 1
            end -= 1
        return start,end

    def literal(self,start,end):
        # Only direct integer literals. Let the host handle expressions and conversions.
        start,end = self.ungroup(start,end)
        sign = self.tokens[start][0]
        if sign in ("-","+"):
            start,end = self.ungroup(start+1,end)
        word = self.tokens[start][0]
        if end!=start+1 or not INTEGER.fullmatch(word):
            return None
        raw = word.rstrip("uU")
        decimal = raw[:2].lower() not in ("0x","0b")
        value = int(raw,10 if decimal else 0)
        if sign=="-" and value:
            # Unary minus on an unsigned integer may wrap to a valid small index.
            if raw!=word or (not decimal and 2**31<=value<2**32) or value>=2**63:
                return None
            return -value
        return value

    def check_index(self,name,size,start,end,address):
        index = self.literal(start,end)
        if index is None or 0<=index<size:
            return
        # &a[N] and &(a[N]) form one-past pointers. An intervening operation
        # such as &a[N].field or &(a[N]+1) still uses the out-of-range element.
        if (index==size and address is not None
                and all(self.peek(i)==")" for i in range(address))
                and self.peek(address) not in ("[","(",".","->","++","--")):
            return
        self.fail(f"Index {index} out of bounds for {name!r} with length {size}.",
                  start,f"Use an index from 0 to {size-1}.")

    def atom(self,address=None):
        begin = self.i
        start_effects = self.effects
        t = self.peek()
        if self.eat("sizeof"):
            if self.peek() in self.types or self.peek()=="(":
                self.fail("sizeof expects a variable name.",hint="Use sizeof name, for example sizeof items.")
            name = self.ident()
            self.reference(name,self.i-1)
            if (name not in self.symbols.variables and not any(name in s for s in self.scopes)
                    and self.symbols.bad_size is None):
                # Defer until later declarations have supplied any order hint.
                _,line,col = self.tokens[self.i-1]
                exc = Error("E_APP","sizeof expects a visible variable name.",line,col,
                            "Use sizeof name, for example sizeof items.")
                exc.file = self.path
                self.symbols.bad_size = exc
            return "sizeof("+name+")"
        if t in ("!","~","-","+","&","*","++","--"):
            if t in ("++","--"):
                self.effects += 1
            val = "("+self.take()+" "+self.atom(0 if t=="&" else None)+")"
            if self.last_array and self.last_array[:2]==(begin+1,self.i):
                name,dims,fields,callback,designator = self.last_array[2:]
                if t=="*" and (dims or callback):
                    # Dereferencing a callback value yields a function, while
                    # dereferencing a pointer to a callback yields a variable.
                    self.last_array = (begin,self.i,name,dims[1:],fields,callback,not dims)
                elif t=="&" and (fields or callback):
                    depth = dims if designator else [None,*dims]
                    self.last_array = (begin,self.i,name,depth,fields,callback,False)
                elif t in ("++","--") and dims and dims[0] is None:
                    self.last_array = (begin,self.i,name,dims,fields,callback,False)
            return val
        dims,fields,callback = (),None,None
        designator = False
        if self.eat("("):
            at = self.i
            val = "("+self.expr(address=None if address is None else address+1)+")"
            self.need(")")
            # Only propagate dimensions when the entire parenthesized
            # expression was a tracked reference, including (grid[i]).
            if self.last_array and self.last_array[:2]==(at,self.i-1):
                name,dims,fields,callback,designator = self.last_array[2:]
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
            if INTEGER.fullmatch(t):
                raw = t.rstrip("uU")
                base = 0 if raw[:2].lower() in ("0x","0b") else 10
                if len(raw)>128 or int(raw,base)>2**64-1:
                    self.fail("Integer literal exceeds the 64-bit range.")
            val = self.take()
            if re.fullmatch(r"0[0-9]+[uU]?",val):
                val = (val.rstrip('uU').lstrip("0") or "0")+("u" if val[-1] in "uU" else "")
        else:
            val = name = self.ident()
            dims,fields,callback = self.reference(name,self.i-1) or ((),None,None)
        while True:
            if self.eat("("):
                callee_end = self.i-1
                before = self.effects
                args = []
                if not self.eat(")"):
                    while True:
                        args.append(self.expr())
                        if not self.eat(","):
                            break
                    self.need(")")
                pending = self.symbols.pending
                self.effects += 1
                call = None
                if (self.inside and pending is not None and callback and not dims
                        and args and self.effects>start_effects+1):
                    # An argument can replace the selected callback. Conversely,
                    # evaluating a subscript on the callee can change a pure argument.
                    call = val,args,callback
                elif self.inside and pending is not None and len(args)>1 and self.effects>before+1:
                    a,b = self.ungroup(begin,callee_end)
                    callee = self.tokens[a][0]
                    if b==a+1 and re.fullmatch(IDENT,callee) and not any(
                            callee in scope for scope in self.scopes):
                        call = callee,args,None
                if call:
                    # NUL cannot occur in a token. Resolve after forward declarations.
                    val = f"\0{len(pending)}\0"
                    pending.append(call)
                else:
                    val += "("+",".join(args)+")"
            elif self.eat("["):
                start = self.i
                val += "["+self.expr()+"]"
                self.need("]")
                if dims:
                    if dims[0] is not None:
                        self.check_index(name,dims[0],start,self.i-1,address)
                    dims = dims[1:]
                    continue
                # C accepts i[array] as well as array[i]. Only trust a
                # tracked reference covering the whole bracket expression.
                if self.last_array and self.last_array[:2]==(start,self.i-1):
                    name,dims,fields,callback,designator = self.last_array[2:]
                    if dims:
                        if dims[0] is not None:
                            self.check_index(name,dims[0],begin,start-1,address)
                        dims = dims[1:]
                        continue
            elif self.peek() in (".","->"):
                op,name = self.take(),self.ident()
                val += op+name
                if fields and len(dims)==(1 if op=="->" else 0):
                    dims,fields,callback = fields.get(name) or ((),None,None)
                    continue
            elif self.peek() in ("++","--"):
                self.effects += 1
                val = "("+val+self.take()+")"
                if dims and dims[0] is None:
                    continue
            else:
                if dims or fields or callback:
                    self.last_array = (begin,self.i,name,dims,fields,callback,designator)
                return val
            dims,fields,callback = (),None,None

    def expr(self,minimum=1,address=None):
        left = self.atom(address)
        compared = False
        while (prec:=POWER.get(self.peek(),0))>=minimum:
            if prec==POWER["=="]:
                if compared:
                    self.fail("Parenthesize consecutive comparisons.")
                compared = True
            op = self.take()
            if prec==1:
                self.effects += 1
            if op=="?":
                yes = self.expr()
                self.need(":")
                left = f"({left}?{yes}:{self.expr(prec)})"
            else:
                rhs = self.expr(prec if prec==1 else prec+1)
                left = f"({left} {op} {rhs})"
        return left

    def variables(self,storage="",fields=None,single=False):
        typ = self.typ()
        decls = []
        while True:
            at = self.i
            decl = name = self.ident()
            dims = []
            unsized = self.peek()=="[" and self.peek(1)=="]"
            while self.eat("["):
                start = self.i
                decl += "["+("" if self.peek()=="]" else self.expr())+"]"
                size = self.literal(start,self.i)
                if size is not None and size<=0:
                    self.fail(f"Array length for {name!r} must be positive.",start,
                              "Use a length of at least 1.")
                dims.append(size)
                self.need("]")
            binding = self.binding(typ,dims)
            if fields is not None:
                fields[name] = binding
            elif self.scopes:
                self.scopes[-1][name] = binding
            else:
                self.declare(name,at,binding)
            if self.eat("="):
                start = self.i
                decl += "="+self.init()
                if unsized:
                    # The variable shadows prior bindings during its own initializer.
                    bounds = binding[0]
                    bounds[0] = self.inferred_length(typ,len(dims),start)
            decls.append(storage+typ+" "+decl+";")
            if not self.eat(","):
                break
            if single:
                self.fail("Loop initializer declares one variable.")
        self.need(";")
        return "".join(decls)

    def block(self):
        self.need("{")
        self.scopes.append({})
        out = ["{"]
        while not self.eat("}"):
            out.append(self.mark()+self.statement())
        self.scopes.pop()
        return "".join(out)+"}"

    def body(self):
        if self.peek()=="{":
            return self.block()
        self.scopes.append({})
        statement = self.statement()
        self.scopes.pop()
        return "{"+statement+"}"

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
                self.scopes.append({})
                if self.peek() in self.types:
                    init = self.variables(single=True)
                else:
                    init = (self.expr() if self.peek()!=";" else "")+";"
                    self.need(";")
                cond = self.expr()
                self.need(";")
                step = self.expr()
                self.need(")")
                body = self.body()
                self.scopes.pop()
                return "for("+init+cond+";"+step+")"+body
            var = self.ident()
            start = self.expr() if self.eat("=") else "0"
            self.need(":")
            end = self.expr()
            # Evaluate once, in source order, before the loop variable shadows outer names.
            self.scopes.append({var:()})
            body = self.block()
            self.scopes.pop()
            return ("{int32_t ra_first="+start+";int32_t ra_end="+end+";"
                    +f"for(int32_t {var}=ra_first;{var}<ra_end;++{var})"+body+"}")
        value = self.expr()
        self.need(";")
        return value+";"

    def function(self,mode):
        at = self.i
        name = self.ident()
        if mode!="callback":
            self.declare(name,at,function=True)
        self.need("(")
        params = {}
        args, typ = [], None
        param_types = []
        if not self.eat(")"):
            while True:
                if mode=="host" and args and self.eat("..."):
                    args.append("...")
                    break
                if typ is None or self.peek() in self.types:
                    typ = self.typ()
                param = self.ident()
                params[param] = self.binding(typ,[])
                args.append(typ+" "+param)
                param_types.append(typ)
                if not self.eat(","):
                    break
            self.need(")")
        result = self.typ() if self.eat(":") else "void"
        # In a function result only, the last pointer star may touch '='.
        adjacent = mode in ("","pub") and result!="void" and self.eat("*=")
        if adjacent:
            result += "*"
        prefix = {"host":"extern ","pub":"","callback":"typedef ","":"static "}[mode]
        if mode=="callback":
            self.types[name] = name
            self.symbols.callbacks[name] = param_types
            name = "(*"+name+")"
        elif "..." not in args:
            self.symbols.direct[name] = param_types
        sig = prefix+result+" "+name+"("+(",".join(args) or "void")+")"
        if mode in ("host","callback"):
            self.need(";")
            return sig+";",""
        self.inside = True
        self.scopes.append(params)
        if adjacent or self.eat("="):
            value = self.expr()
            self.need(";")
            body = "{return "+value+";}"
        else:
            body = self.block()
        self.scopes.pop()
        self.inside = False
        return sig+";",sig+body

    def unit(self,decls,protos,bodies):
        try:
            self.declarations(decls,protos,bodies)
        except RecursionError:
            self.fail("Application nesting is too deep.")

    def declarations(self,decls,protos,bodies):
        while self.peek():
            mark = self.mark()
            if self.eat("rec"):
                name = self.ident()
                self.need("{")
                if self.peek()=="}":
                    self.fail("A record needs fields.")
                fields,members = [],{}
                while not self.eat("}"):
                    fields.append(self.variables(fields=members))
                self.types[name] = name
                self.symbols.records[name] = members
                decls.append(mark+"typedef struct {"+"".join(fields)+"} "+name+";")
            elif self.eat("type"):
                name = self.ident()
                self.need("=")
                typ = self.typ()
                self.need(";")
                self.types[name] = name
                self.symbols.aliases[name] = self.canonical(typ)
                decls.append(mark+"typedef "+typ+" "+name+";")
            elif self.eat("enum"):
                self.need("{")
                names = []
                while True:
                    name = self.ident()
                    names.append(name+("="+self.expr() if self.eat("=") else ""))
                    self.symbols.constants.add(name)
                    if not self.eat(","):
                        break
                self.need("}")
                decls.append(mark+"enum {"+",".join(names)+"};")
            elif self.peek() in self.types:
                bodies.append((mark,self.variables("static ")))
            else:
                mode = self.take() if self.peek() in ("host","pub","callback") else ""
                proto,body = self.function(mode)
                (decls if mode=="callback" else protos).append(mark+proto)
                if body:
                    bodies.append((mark,body))


DEFERRED = re.compile(r"\x00([0-9]+)\x00")


def ordered(body,symbols,aliases):
    """Sequence effectful calls in place, even in a loop or lazy branch."""
    if "\0" not in body:
        return body
    slots = []
    def substitute(match):
        name,values,callback = symbols.pending[int(match[1])]
        if callback:
            name = DEFERRED.sub(substitute,name)
        args = [DEFERRED.sub(substitute,v) for v in values]
        types = symbols.callbacks[callback] if callback else symbols.direct.get(name,())
        if len(types)!=len(args):
            return name+"("+",".join(args)+")"
        temps,steps = [],[]
        # A parameter can shadow a typedef declared later in the source.
        # Use private type aliases at file scope. The final argument can stay
        # in the call because every earlier value has already been captured.
        def capture(typ,value):
            alias = aliases.setdefault(typ,f"ra_type{len(aliases)}")
            temp = f"ra_arg{len(slots)}"
            slots.append(alias+" "+temp+";")
            steps.append(temp+"=("+value+")")
            return temp
        if callback:
            name = capture(callback,name)
        for typ,value in zip(types[:-1],args[:-1]):
            temps.append(capture(typ,value))
        steps.append(name+"("+",".join([*temps,args[-1]])+")")
        return "("+",".join(steps)+")"
    code = DEFERRED.sub(substitute,body)
    return code.replace("{","{"+"".join(slots),1)


def translate(units,kernels):
    types = TYPES.copy()
    decls = ["#include <stdint.h>\ntypedef const char *ra_str;"]
    protos, bodies = [], []
    symbols = Symbols()
    symbols.pending = []
    exports = set()
    for fn in kernels:
        exports.add(fn.symbol)
        typ = emit.TYPES[fn.width]
        forms = {"in":"const "+typ+" *","out":typ+" *","scalar":typ}
        symbols.direct[fn.symbol] = [forms[p.role] for p in fn.params]+["uint64_t"]
        decls.append("static inline "+emit.definition(fn,"rillpriv_"))
        if not fn.output:
            exports.add("one_"+fn.name)
            symbols.direct["one_"+fn.name] = [typ]*len(fn.params)
            args = [f"{emit.TYPES[fn.width]} a{i}" for i in range(len(fn.params))]
            values = [("&" if p.role=="in" else "")+f"a{i}" for i,p in enumerate(fn.params)]
            decls.append(f"static inline {emit.TYPES[fn.lane.width]} one_{fn.name}("
                         +",".join(args)+"){return "+fn.symbol+"("+",".join(values)+",1);}")
    for path,text in units:
        Parser(path,text,types,symbols).unit(decls,protos,bodies)
    symbols.finish()
    # Context queries can cover partial projects. Only translation requires
    # every name to resolve without relying on headers in the generated C.
    for name,(path,line,col) in symbols.unresolved.items():
        if name not in symbols.globals and name not in symbols.constants and name not in exports:
            exc = Error("E_APP",f"Unknown name {name!r}.",line,col,
                        "Include its source file or declare external functions with host.")
            exc.file = path
            raise exc
    if not bodies:
        raise Error("E_APP","An application needs a definition.")
    aliases = {}
    code = [mark+ordered(body,symbols,aliases) for mark,body in bodies]
    decls.extend(f"typedef {typ} {alias};" for typ,alias in aliases.items())
    return "\n".join(decls+protos+code)+"\n"
