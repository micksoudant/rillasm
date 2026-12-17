"""RillASM 1.0. The Python parser supplies syntax only. Never execute source."""
import ast as A
import re
import warnings
import primitives as prim
from storage import slot, array_argument, width

INT = {"u8": 8, "u16": 16, "i32": 32, "i64": 64, "u32": 32, "u64": 64}
FLOAT = {"f32", "f64"}
CTYPE = {"u16": "uint16_t", "i32":"int32_t", "i64":"int64_t", "u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t",
         "f32": "float", "f64": "double", "void": "void"}
TYPES = set(CTYPE) - {"void"}
EXTRA = {"text":"const char *", "buf":"rl_buf", "v64":"rv_type"}
CTYPE.update(EXTRA)
RESERVED = set(prim.RESULT) | set(CTYPE) | {"sum", "store", "kernel", "In", "Out", "Buf", "zeros",
                          "range", "len", "print", "read_byte", "chunks", "records"}
# New library functions remain shadowable so that 0.2 source keeps compiling.
RESERVED -= {"batch","utf8","be16","be32","be64","mulhi","pick","count","decimal","slurp","fastmask","between","emit","digits","signed","repeat","same","compare",
             "find","filesize","mulmod","ctz","load16","load32","load64","save16","save32","save64"}
OPS = {A.Add: "+", A.Sub: "-", A.Mult: "*", A.BitXor: "^", A.BitOr: "|",
       A.BitAnd: "&", A.Mod: "%", A.FloorDiv: "/", A.Div: "/",
       A.LShift: "<<", A.RShift: ">>"}
CMP = {A.Eq: "==", A.NotEq: "!=", A.Lt: "<", A.Gt: ">", A.LtE: "<=", A.GtE: ">="}


class Error(Exception):
    def __init__(self, node, code, message, hint=""):
        line = getattr(node, "lineno", 1) or 1
        end = getattr(node, "end_lineno", None) or line
        source = getattr(node, "source_lines", ())
        def column(n, offset):
            if 1 <= n <= len(source):
                return len(source[n-1].encode("utf-8")[:offset].decode("utf-8")) + 1
            return offset + 1
        start = column(line, getattr(node, "col_offset", 0))
        finish = column(end, getattr(node, "end_col_offset", None) or 0)
        if isinstance(node, SyntaxError):
            start = max(1, node.offset or 1)
            finish = node.end_offset or start
        self.info = dict(code=code, line=line, column=start, end_line=max(line,end),
                         end_column=max(start if end<=line else 1,finish),
                         message=message, hint=hint)
        if getattr(node, "source_file", None):
            self.info["file"] = node.source_file
        super().__init__(message)


def located(node, origin):
    node.source_file = getattr(origin, "source_file", None)
    node.source_lines = getattr(origin, "source_lines", ())
    return A.copy_location(node, origin)


def name(node):
    return node.id if isinstance(node, A.Name) else ""


def ident(node, s):
    if not re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*", s) or s in RESERVED:
        raise Error(node, "E_NAME", f"Invalid or reserved name {s!r}", "Use a fresh ASCII identifier.")
    return s


def annotation(node, allowed=()):
    if name(node) in TYPES or (name(node) in EXTRA and allowed):
        return name(node)
    if isinstance(node, A.Subscript) and name(node.value) in allowed and name(node.slice) in TYPES:
        return name(node.value) + ":" + name(node.slice)
    raise Error(node, "E_TYPE", "Invalid type", "Use a scalar, text, buf or v64" +
                (" or " + "/".join(t + "[T]" for t in allowed) if allowed else ""))


def elem(t):
    return t.split(":")[-1]


def call(node, fn, arity):
    return (isinstance(node, A.Call) and name(node.func) == fn
            and not node.keywords and len(node.args) == arity)


def literal(node, t):
    x = node.value
    if t == "text" and type(x) is str:
        try:
            return prim.quoted(x)
        except ValueError as e:
            raise Error(node, "E_TEXT",str(e)) from None
    if t in INT and type(x) is int and 0 <= x < (1 << (INT[t] - int(t.startswith("i")))):
        return f"(({CTYPE[t]}){x}ULL)"
    if t in FLOAT and type(x) in (float, int) and abs(x) <= (3.4028234663852886e38 if t == "f32" else 1.7976931348623157e308):
        value = f"0x{x:x}p+0" if type(x) is int else x.hex()
        return f"({value}{'f' if t == 'f32' else ''})"
    raise Error(node, "E_LITERAL", f"Literal does not fit {t}", "Check width, sign and decimal point.")


def binary(node, t, left, right, kernel=False):
    if t=="v64" and type(node.op) in prim.VOPS:
        return f"rv_{prim.VOPS[type(node.op)]}({left},{right})"
    op = OPS.get(type(node.op))
    valid = {"+", "-", "*"}
    if t in INT:
        valid |= {"^", "|", "&"}
        if not kernel:
            valid |= {"<<", ">>", "%", "/"}
    elif not kernel:
        valid.add("/")
    if (op not in valid or (t in INT and isinstance(node.op, A.Div))
            or (t in FLOAT and isinstance(node.op, A.FloorDiv))):
        raise Error(node, "E_OP", f"Unsupported operator for {t}",
                    "Use + - * or integer & | ^ in kernels. Integer division uses // in functions.")
    if t in ("text","buf","v64"):
        raise Error(node, "E_OP", f"Unsupported operator for {t}.")
    if t in ("i32","i64"):
        if op in ("/","%"):
            kind = "div" if op=="/" else "rem"
            return f"rill_priv_{kind}_{t}({left},{right})"
        if op != ">>":
            left = f"(uint{INT[t]}_t)({left})"
    if t in ("u8","u16"):
        left = f"(uint32_t)({left})"
    if op in ("<<", ">>"):
        right = f"(({right}) & {INT[t] - 1}u)"
    if t in INT and op in ("/", "%"):
        right = f"rill_priv_nz_{t}({right})"
    return f"(({CTYPE[t]})(({left}) {op} ({right})))"


class Function:
    def __init__(self,node,args,ret,kernel,layouts):
        self.node,self.args,self.ret,self.kernel=node,args,ret,kernel
        self.module=self.output=self.body=""
        self.export=False
        self.tree=self.lane=None
        self.inferred={}
        self.params={k:slot(k,t,0,layout=layouts.get(k)) for k,t in args.items()}
        self.bindings={}
        self.inputs=[]
        self.display=False

    @property
    def arrays(self):
        return [k for k,p in self.params.items() if p.array]

    @property
    def internal(self):
        return any(p.layout for p in self.params.values()) or bool(self.module) or "v64" in self.args.values() or self.ret=="v64"

    @property
    def symbol(self):
        prefix = f"rill_priv_m{len(self.module)}_{self.module}_" if self.module else "rill_"
        return prefix + self.node.name

    def proto(self):
        params = [p.parameter(self.kernel) for p in self.params.values()]
        if self.arrays:
            params.append("uint64_t count")
        return f"{CTYPE[self.ret]} {self.symbol}({', '.join(params) or 'void'})"


def signature(f, layouts):
    if not isinstance(f, A.FunctionDef):
        raise Error(f, "E_TOP", "Only function definitions are allowed.")
    ident(f, f.name)
    a = f.args
    if (a.posonlyargs or a.kwonlyargs or a.vararg or a.kwarg or a.defaults
            or getattr(f, "type_params", None) or f.name.startswith("priv_")):
        raise Error(f, "E_SIGNATURE", "Use typed positional parameters and avoid the priv_ prefix.")
    if f.decorator_list and [name(d) for d in f.decorator_list] != ["kernel"]:
        raise Error(f, "E_DECORATOR", "Only @kernel is supported.")
    # Omit signature types only for an unambiguous single sum or store.
    simple = f.body[0] if len(f.body) == 1 and f.returns is None else None
    reduce = isinstance(simple, A.Return) and call(simple.value, "sum", 1)
    store = isinstance(simple, A.Expr) and call(simple.value, "store", 2)
    dest = name(simple.value.args[0]) if store else ""
    args,records = {},{}
    for arg in a.args:
        if arg.annotation is None and (reduce or store) and arg.arg not in args:
            args[ident(arg, arg.arg)] = "Out:u32" if arg.arg == dest else "In:u32"
            continue
        if arg.annotation is None and arg.arg not in args and not f.decorator_list:
            args[ident(arg,arg.arg)]="u64"
            continue
        if arg.arg in args or arg.annotation is None:
            raise Error(arg, "E_PARAM", "Every parameter needs a unique name and a type.")
        ann = arg.annotation
        if isinstance(ann,A.Subscript) and name(ann.value)=="Span":
            key = name(ann.slice)
            if key not in layouts or reduce or store or f.decorator_list:
                raise Error(ann,"E_SPAN","Expected Span[Record] in a regular function.")
            args[ident(arg,arg.arg)] = "Span$"+layouts[key].tag
            records[arg.arg]=layouts[key]
        else:
            args[ident(arg, arg.arg)] = annotation(ann, ("In", "Out"))
    ret = "u32" if reduce else "void" if store else name(f.returns)
    if not f.returns and not ret and not f.decorator_list:
        ret = "u32" if f.name == "main" else "void"
    if ret == "buf" or (isinstance(f.returns,A.Subscript) and name(f.returns.value)=="Span"):
        raise Error(f, "E_LIFETIME","A borrowed buffer cannot escape its owner.")
    if ret not in CTYPE:
        raise Error(f, "E_RETURN", "Specify a return type, e.g. -> u64 or -> void.")
    if f.name == "main" and (args or ret != "u32" or f.decorator_list or reduce or store):
        raise Error(f, "E_MAIN", "Use def main() -> u32:")
    if ret != "void" and any(t.startswith("Out:") for t in args.values()):
        raise Error(f, "E_EFFECT", "Only void functions may write Out buffers.")
    return Function(f, args, ret, bool(f.decorator_list or reduce or store),records)


def kernel_body(fn):
    f = fn.node
    outputs = [k for k,p in fn.params.items() if p.kind=="Out"]
    if not fn.arrays or len(f.body) != 1:
        raise Error(f, "E_KERNEL", "A kernel needs a buffer and exactly one sum or store.")
    s = f.body[0]
    if isinstance(s, A.Return) and call(s.value, "sum", 1) and fn.ret != "void":
        t, fn.tree = fn.ret, s.value.args[0]
    elif (isinstance(s, A.Expr) and call(s.value, "store", 2) and
          fn.ret == "void" and outputs == [name(s.value.args[0])]):
        fn.output, fn.tree = outputs[0], s.value.args[1]
        t = fn.params[fn.output].element
    else:
        raise Error(s, "E_KERNEL", "Expected return sum(expr) or store(out, expr).",
                    "A store requires one Out[T] and -> void.")
    if t not in TYPES or t.startswith("i"):
        raise Error(f, "E_WIDTH","Use unsigned integer or float kernels.")
    if any(p.element != t for p in fn.params.values()):
        raise Error(f, "E_WIDTH", "All kernel operands must share the element type.")

    from lanes import checked, c_expr
    fn.lane = checked(fn.tree,fn,t)
    rhs = c_expr(fn.lane)
    pre, post = "", ""
    if fn.output:
        action = f"v_{fn.output}[i] = {rhs};"
    else:
        pre, post = f"    {CTYPE[t]} acc = 0;\n", "    return acc;\n"
        action = f"acc += {rhs};"
    return f"{pre}    for (uint64_t i = 0; i < count; ++i) {{\n        {action}\n    }}\n{post}"


from layouts import Records


class DefaultWidth:
    """A preferred type when no typed operand constrains the expression."""
    __slots__ = ("type",)

    def __init__(self, t):
        self.type = t


DEFAULT_WIDTH = {t:DefaultWidth(t) for t in (*INT,"f64")}


def resolve_width(t):
    return t.type if isinstance(t,DefaultWidth) else t


class Lower(Records):
    """Type-check functions while lowering into a small subset of C11."""
    def __init__(self, fn, funcs, layouts):
        self.layouts = layouts
        self.fn, self.funcs = fn, funcs
        self.env = fn.params.copy()
        self.scopes = [0]
        self.next_scope = 1
        self.indices = set()
        self.locals_bytes = 0
        self.tables = {}
        self.lines = []
        self.depth = 1
        self.loops = 0
        self.effect = None

    def put(self, s):
        self.lines.append("    " * self.depth + s)

    def binding(self, x):
        k = name(x)
        if k not in self.env:
            import difflib
            near = difflib.get_close_matches(k, self.env, n=1)
            raise Error(x, "E_UNKNOWN", f"Unknown variable {k!r}",
                        f"Did you mean {near[0]}?" if near else "Declare a typed local before use.")
        return self.env[k]

    def lookup(self,x):
        return self.binding(x).type

    def roots(self,x):
        # Called after checking a borrowed byte-buffer expression. Owned allocations
        # are only permitted in declarations, never inside a conditional or slice.
        if isinstance(x,A.IfExp):
            return self.roots(x.body) | self.roots(x.orelse)
        if call(x,"slice",3):
            return self.roots(x.args[0])
        return self.binding(x).roots

    def declare(self, x, t, **facts):
        k = ident(x, name(x))
        if k in self.env:
            raise Error(x, "E_SHADOW", f"{k} is already declared.", "Use assignment or a fresh name.")
        p = slot(k,t,self.scopes[-1],**facts)
        if any(scope not in self.scopes for scope,_ in p.roots):
            raise Error(x,"E_LIFETIME","View would outlive its storage.")
        self.env[k] = p
        self.fn.bindings[(x.lineno,x.col_offset)] = p
        return "v_" + k

    def natural(self, x):
        return resolve_width(self.infer(x))

    def common(self, a, b):
        # Prefer the first fixed operand, then the first default width.
        # expr still checks both operands against the chosen type.
        left = self.infer(a)
        if isinstance(left,str):
            return left
        right = self.infer(b)
        return right if isinstance(right,str) else left or right

    def infer(self, x):
        if isinstance(x,A.Attribute):
            return self.member(x,True)
        if isinstance(x,A.Constant):
            if type(x.value) is str:
                return "text"
            if type(x.value) is float:
                return DEFAULT_WIDTH["f64"]
        if isinstance(x,A.IfExp):
            return self.common(x.body,x.orelse)
        if isinstance(x, A.Name):
            return self.lookup(x)
        if isinstance(x, A.Subscript):
            t = self.lookup(x.value)
            return "u8" if t in ("buf","text") else elem(t)
        if isinstance(x, A.Call):
            key = name(x.func)
            if key in prim.RESULT and key not in self.funcs and key not in self.layouts:
                return prim.RESULT[key]
            if key in TYPES:
                return key
            if key in self.funcs:
                return self.funcs[key].ret
            if key == "len":
                return "u64"
        if isinstance(x, A.BinOp):
            return self.common(x.left,x.right)
        if isinstance(x, A.UnaryOp):
            operand = self.infer(x.operand)
            if isinstance(x.op,A.Not) and operand in INT:
                return DEFAULT_WIDTH[operand]
            return operand
        return None

    def index(self, x):
        # Only a single unsigned name can widen. Arithmetic still needs u64.
        if isinstance(x, A.Name) and self.lookup(x) in ("u8", "u16", "u32"):
            return f"((uint64_t)(v_{x.id}))"
        return self.expr(x, "u64")

    def access(self, x, write=False):
        p = self.binding(x.value)
        k = "v_"+p.name
        if p.type=="text" and not write:
            i = self.index(x.slice)
            return f"((const uint8_t*){k})[rill_priv_index({i},strlen({k}))]","u8"
        if not (p.array or p.kind=="buf") or ("w" if write else "r") not in p.access:
            raise Error(x, "E_ACCESS", "Bad buffer access", "In is read-only, Out write-only, Buf local.")
        index = self.index(x.slice)
        if p.kind=="buf":
            return f"(*rl_at({k},{index},1))",p.element
        return f"{k}[rill_priv_index({index}, {p.length()})]",p.element

    def invoke(self, x):
        key = name(x.func)
        if key in prim.RESULT and key not in self.funcs and key not in self.layouts:
            try:
                if key in ("window","present","keys","ticks","waitns"):
                    self.fn.display=True
                if key=="read" or (key=="source" and (self.loops or self.fn.node.name!="main")):
                    self.fn.inputs.append(key)
                return prim.emit(self,x,key),prim.RESULT[key]
            except ValueError as e:
                raise Error(x,"E_BUILTIN",str(e)) from None
        if key not in self.funcs or key == "main":
            raise Error(x, "E_CALL", f"Unknown or unavailable function {key!r}")
        fn = self.funcs[key]
        if not call(x, key, len(fn.args)):
            error=Error(x, "E_ARITY", f"Expected {len(fn.args)} positional arguments for {key}.")
            error.callee=fn
            raise error
        values, seen, extents = [], {}, {}
        for arg,p in zip(x.args,fn.params.values()):
            if p.kind=="Span":
                actual=self.binding(arg)
                if actual.kind!="Span" or actual.layout is not p.layout:
                    raise Error(arg,"E_SPAN","Pass a named span of the declared record type.")
                values.append("v_"+actual.name)
            elif p.array:
                actual=self.binding(arg)
                array_argument(arg,actual,p,seen)
                extents[actual.extent]=actual
                values.append("v_"+actual.name)
            else:
                values.append(self.expr(arg,p.type))
        if extents:
            if len(extents)!=1:
                raise Error(x, "E_LENGTH", "All buffers must have the same proven length.")
            values.append(next(iter(extents.values())).length())
        return f"{fn.symbol}({', '.join(values)})", fn.ret

    def expr(self, x, t=None):
        t = t or self.natural(x) or "u64"
        if t not in TYPES and t not in EXTRA:
            raise Error(x, "E_SCALAR", "Expected a scalar expression.")
        if (isinstance(x,(A.Compare,A.BoolOp)) or (isinstance(x,A.Constant) and type(x.value) is bool)
                or (isinstance(x,A.UnaryOp) and isinstance(x.op,A.Not))):
            if t not in INT:
                raise Error(x,"E_TEST","Boolean results require integer type.")
            return f"(({CTYPE[t]})({self.condition(x)}))"
        if isinstance(x, A.Constant):
            return literal(x, t)
        if isinstance(x, A.Name):
            val, actual = "v_" + x.id, self.lookup(x)
        elif isinstance(x, A.Attribute):
            val, actual = self.member(x)
        elif isinstance(x, A.Subscript):
            val, actual = self.access(x)
        elif isinstance(x,A.IfExp):
            return f"({self.condition(x.test)} ? {self.expr(x.body,t)} : {self.expr(x.orelse,t)})"
        elif isinstance(x, A.BinOp):
            return binary(x, t, self.expr(x.left, t), self.expr(x.right, t))
        elif t in TYPES and isinstance(x, A.UnaryOp) and (isinstance(x.op, A.USub) or
                                          (t in INT and isinstance(x.op, A.Invert))):
            op = "-" if isinstance(x.op, A.USub) else "~"
            if (t in ("i32","i64") and op=="-" and isinstance(x.operand,A.Constant)
                    and type(x.operand.value) is int and x.operand.value==1<<(INT[t]-1)):
                return f"INT{INT[t]}_MIN"
            cast = f"(uint{INT[t]}_t)" if t in ("i32","i64") else ""
            return f"(({CTYPE[t]})({op}({cast}({self.expr(x.operand, t)}))))"
        elif call(x,"len",1):
            arg = x.args[0]
            actual = "u64"
            binding=self.binding(arg) if name(arg) else None
            if binding and binding.extent is not None:
                val = binding.length()
            elif self.natural(arg)=="text":
                val = f'((uint64_t)strlen({self.expr(arg,"text")}))'
            elif self.natural(arg)=="buf":
                val = f'({self.expr(arg,"buf")}).n'
            else:
                raise Error(x,"E_LENGTH","len expects a buffer or text.")
        elif isinstance(x, A.Call) and name(x.func) in TYPES and call(x, name(x.func), 1):
            actual = name(x.func)
            src = self.natural(x.args[0]) or actual
            if src not in TYPES:
                raise Error(x,"E_CAST","Only scalar casts are supported.")
            if src in FLOAT and actual in INT and isinstance(x.args[0],A.Constant):
                raise Error(x,"E_LITERAL","Float literal cannot be used as an integer.")
            if src in FLOAT and actual in INT:
                raise Error(x, "E_CAST", "Float to integer casts are unsupported.")
            val = f"(({CTYPE[actual]})({self.expr(x.args[0], src)}))"
        elif isinstance(x, A.Call):
            val, actual = self.invoke(x)
        else:
            raise Error(x, "E_EXPR", "Unsupported expression.")
        if actual != t:
            raise Error(x, "E_MISMATCH", f"Expected {t}, found {actual}.",
                        f"Use {t}(value) for an explicit scalar conversion.")
        return val

    def condition(self, x):
        if isinstance(x,A.Constant) and type(x.value) is bool:
            return "(1)" if x.value else "(0)"
        if isinstance(x,A.UnaryOp) and isinstance(x.op,A.Not):
            return "(!" + self.condition(x.operand) + ")"

        if isinstance(x, A.BoolOp):
            sep = " && " if isinstance(x.op, A.And) else " || "
            return "(" + sep.join(self.condition(v) for v in x.values) + ")"
        if isinstance(x, A.Compare) and len(x.ops) == 1 and type(x.ops[0]) in CMP:
            a, b = x.left, x.comparators[0]
            t = resolve_width(self.common(a,b)) or "u64"
            if t in ("v64","buf") or ":" in t:
                raise Error(x,"E_TEST","Use scalar or text comparisons.")
            if t == "text":
                return f"(strcmp({self.expr(a,t)}, {self.expr(b,t)}) {CMP[type(x.ops[0])]} 0)"
            return f"({self.expr(a,t)} {CMP[type(x.ops[0])]} {self.expr(b,t)})"
        # Infer the whole value first, including the unselected ternary arm.
        # Applying truth separately to each arm can lose a narrow width.
        t = self.natural(x)
        if t is None and isinstance(x,(A.Constant,A.BinOp,A.UnaryOp,A.IfExp)):
            t = "u64"
        if t in INT:
            return f"({self.expr(x,t)} != 0)"
        raise Error(x, "E_TEST", "Use an integer condition or comparison.")

    def block(self, body, index=None, index_type="u64"):
        old = self.env.copy(), self.indices.copy()
        self.scopes.append(self.next_scope)
        self.next_scope += 1
        self.depth += 1
        if index:
            self.declare(index, index_type, iteration=index_type=="buf")
            self.indices.add(index.id)
        returns = False
        for s in body:
            if returns:
                raise Error(s, "E_DEAD", "Statement after unconditional return.")
            returns = self.statement(s)
        self.depth -= 1
        self.scopes.pop()
        self.env, self.indices = old
        return returns

    def statement(self, s):
        if isinstance(s,(A.Break,A.Continue)):
            if not self.loops:
                raise Error(s,"E_LOOP","Use break and continue inside loops.")
            self.put("break;" if isinstance(s,A.Break) else "continue;")
            return False
        if isinstance(s,A.AugAssign) and isinstance(s.target,(A.Attribute,A.Subscript)):
            self.effect = None
            if isinstance(s.target,A.Attribute):
                lhs,t = self.member(s.target)
            else:
                storage = self.binding(s.target.value)
                if storage.kind not in ("buf","Buf") or storage.access!="rw":
                    raise Error(s.target,"E_ACCESS","An update needs readable and writable storage.",
                                "Use buf or a local Buf.")
                lhs,t = self.access(s.target, True)
            # Sequence index evaluation, checked load and RHS even across aliases.
            self.put(f"{{ {CTYPE[t]} *field = &{lhs};")
            self.put(f"{CTYPE[t]} old = *field;")
            self.put("*field = "+binary(s,t,"old",self.expr(s.value,t))+"; }")
            return False
        if isinstance(s,A.AugAssign) and isinstance(s.target,A.Name):
            rhs = located(A.BinOp(s.target,s.op,s.value),s)
            s = located(A.Assign([s.target],rhs),s)
        if isinstance(s,A.Assign) and len(s.targets)==1 and isinstance(s.targets[0],A.Name):
            dst = s.targets[0]
            if self.record_binding(dst,s.value):
                return False
            if dst.id not in self.env:
                t = self.natural(s.value) or "u64"
                if t not in TYPES and t not in EXTRA:
                    raise Error(s,"E_INFER","Cannot infer local type.")
                self.fn.inferred[(s.lineno,s.col_offset)] = t
                s = located(A.AnnAssign(dst,A.Name(t,A.Load()),s.value,1),s)
        self.effect = s.value if isinstance(s,(A.AnnAssign,A.Assign)) else None
        if isinstance(s, A.Return):
            if (s.value is None) != (self.fn.ret == "void"):
                raise Error(s, "E_RETURN", "Return value must match the declared type.")
            self.put("return" + ((" " + self.expr(s.value, self.fn.ret)) if s.value else "") + ";")
            return True
        if isinstance(s, A.AnnAssign) and s.simple and s.value:
            t, x = annotation(s.annotation, ("Buf",)), s.value
            if t=="buf" and call(x,"slurp",0) and "slurp" not in self.funcs:
                self.fn.inputs.append("slurp")
                self.put(f"rl_buf {self.declare(s.target,t)} __attribute__((cleanup(rl_drop))) = rl_slurp();")
            elif t=="buf" and call(x,"buffer",1):
                size = self.expr(x.args[0],"u64")
                var = self.declare(s.target,t)
                self.put(f"rl_buf {var} __attribute__((cleanup(rl_drop))) = rl_buffer({size});")
            elif t.startswith("Buf:"):
                if not (call(x, "zeros", 1) and isinstance(x.args[0], A.Constant)
                        and type(x.args[0].value) is int and 1 <= x.args[0].value <= 65536):
                    raise Error(x, "E_SIZE", "Use zeros(N) with literal N in 1..65536.")
                n = x.args[0].value
                self.locals_bytes += n * width(elem(t))
                if self.locals_bytes > 65536:
                    raise Error(x, "E_STACK", "Local buffers exceed 64 KiB in one function.")
                var = self.declare(s.target, t, size=n)
                self.put(f"{CTYPE[elem(t)]} {var}[{n}] = {{0}};")
            else:
                if call(x, "read_byte", 0) and self.fn.node.name == "main" and t == "u32":
                    self.fn.inputs.append("read_byte")
                    rhs = "rl_read_byte()"
                else:
                    rhs = self.expr(x, t)
                roots = self.roots(x) if t=="buf" else None
                var = self.declare(s.target,t,borrow=roots)
                self.put(f"{CTYPE[t]} {var} = {rhs};")
        elif isinstance(s, A.Assign) and len(s.targets) == 1:
            dst = s.targets[0]
            if isinstance(dst,A.Attribute):
                lhs,t = self.member(dst)
            elif isinstance(dst, A.Subscript):
                lhs, t = self.access(dst, True)
            elif isinstance(dst, A.Name) and dst.id not in self.indices:
                lhs, t = "v_" + dst.id, self.lookup(dst)
                if t.startswith("Value$") and isinstance(s.value,A.Name) and self.lookup(s.value)==t:
                    self.put(f"{lhs} = v_{s.value.id};")
                    return False
                if t=="buf" or t.startswith("Span$"):
                    raise Error(s,"E_LIFETIME","Buffer bindings are fixed. Create a fresh slice.")
            else:
                raise Error(dst, "E_ASSIGN", "Assign to a scalar or writable element.")
            self.put(f"{lhs} = {self.expr(s.value, t)};")
        elif isinstance(s, A.If):
            self.put(f"if ({self.condition(s.test)}) {{")
            yes = self.block(s.body)
            no = False
            if s.orelse:
                self.put("} else {")
                no = self.block(s.orelse)
            self.put("}")
            return yes and no
        elif isinstance(s, A.While) and not s.orelse:
            self.put(f"while ({self.condition(s.test)}) {{")
            self.loops += 1
            self.block(s.body)
            self.loops -= 1
            self.put("}")
        elif isinstance(s,A.For) and not s.orelse and (call(s.iter,"records",1) or call(s.iter,"chunks",1)):
            k=ident(s.target,name(s.target))
            length=self.expr(s.iter.args[0],"u64")
            self.put(f"{{ rl_records rec_{k} __attribute__((cleanup(rl_records_drop)))=rl_records_new({length});")
            kind=name(s.iter.func)
            self.fn.inputs.append(kind)
            if kind=="records" and (self.loops or self.fn.node.name!="main"):
                self.fn.inputs.append("repeatable")
            readfn="rl_records_next" if kind=="records" else "rl_chunks_next"
            self.put(f"for (;;) {{ rl_buf v_{k}={readfn}(&rec_{k}); if (!v_{k}.n) break;")
            self.loops+=1
            self.block(s.body,s.target,"buf")
            self.loops-=1
            self.put("}}")
        elif isinstance(s,A.For) and not s.orelse and isinstance(s.iter,A.Name) and self.lookup(s.iter) in ("buf","text"):
            key=ident(s.target,name(s.target))
            v="v_"+s.iter.id
            data,length=(v+".p",v+".n") if self.lookup(s.iter)=="buf" else (v,f"strlen({v})")
            if self.lookup(s.iter)=="text":
                self.put(f"{{ const char *seq_{key}={v};")
                data,length=f"seq_{key}",f"strlen(seq_{key})"
            self.put(f"for (uint64_t it_{key}=0, lim_{key}={length}; it_{key}<lim_{key}; ++it_{key}) {{")
            self.put(f"    uint8_t v_{key}=(uint8_t){data}[it_{key}];")
            self.loops+=1
            self.block(s.body,s.target,"u8")
            self.loops-=1
            self.put("}}" if self.lookup(s.iter)=="text" else "}")
        elif isinstance(s,A.For) and not s.orelse and (call(s.iter,"range",2) or call(s.iter,"range",3)):
            start,end,*steps=s.iter.args
            a,b=self.expr(start,"u64"),self.expr(end,"u64")
            step=self.expr(steps[0],"u64") if steps else "1ULL"
            i="v_"+ident(s.target,name(s.target))
            self.put(f"for (uint64_t {i}={a}, end_{i}={b}, inc_{i}=rill_priv_nz_u64({step}); {i}<end_{i}; {i}=(end_{i}-{i}<=inc_{i}?end_{i}:{i}+inc_{i})) {{")
            self.loops+=1
            self.block(s.body,s.target)
            self.loops-=1
            self.put("}")
        elif isinstance(s, A.For) and not s.orelse and call(s.iter, "range", 1):
            bound = self.expr(s.iter.args[0], "u64")
            i = "v_" + ident(s.target, name(s.target))
            self.put(f"for (uint64_t {i} = 0, end_{i} = {bound}; {i} < end_{i}; ++{i}) {{")
            self.loops += 1
            self.block(s.body, s.target)
            self.loops -= 1
            self.put("}")
        elif isinstance(s, A.Expr) and isinstance(s.value, A.Call):
            x = s.value
            if (self.fn.ret != "void" and self.fn.node.name != "main"
                    and (name(x.func) in self.funcs or name(x.func) not in
                         ("put","copy","fail","write","say","save16","save32","save64",
                          "repeat","fill32","emit","digits","signed"))):
                raise Error(x, "E_EFFECT", "Use main or a void function for this call.")
            if call(x, "print", 1):
                arg = x.args[0]
                kind = self.natural(arg) or "u64"
                fmt, cast = ("%.17g", "double") if kind in FLOAT else ("%llu", "unsigned long long")
                if kind in ("i32","i64"):
                    fmt, cast = "%lld","long long"
                if kind in EXTRA:
                    raise Error(arg,"E_PRINT","Use say for text or print for numbers.")
                self.put(f'if (printf("{fmt}\\n", ({cast})({self.expr(arg,kind)})) < 0 || fflush(stdout)) rl_ioerr("write");')
            else:
                code, ret = self.invoke(x)
                if ret != "void":
                    raise Error(x, "E_DISCARD", "Use the scalar return value.")
                self.put(code + ";")
        else:
            if isinstance(s,A.For):
                raise Error(s,"E_FOR","Iterate over a named text or buf, range, chunks or records. No loop else.")
            raise Error(s, "E_STMT", "Unsupported statement.", "Declare locals as x: u32 = 0. Use x = x + 1.")
        return False

    def run(self):
        self.depth = 0
        if not self.block(self.fn.node.body) and self.fn.ret != "void":
            raise Error(self.fn.node, "E_RETURN", "A scalar function must return on all paths.")
        decl = [f"    static const uint{8 if isinstance(data,bytes) else 64}_t {k}[] = {{" +
                ",".join(f"{v}ULL" for v in data) + "};"
                for data,k in self.tables.items()]
        return "\n".join(decl+self.lines) + "\n"


def syntax(source, path=None):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", SyntaxWarning)
            warnings.simplefilter("error", DeprecationWarning)
            mod = A.parse(source, filename="input.rill")
    except SyntaxError as e:
        err = Error(e, "E_SYNTAX", e.msg, "Check Python-style indentation and punctuation.")
        if path:
            err.info["file"] = str(path)
        raise err from None
    if not source.isascii():
        # Reject spelling aliases before Python's NFKC normalization can hide them.
        import io, tokenize
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type==tokenize.NAME and not tok.string.isascii():
                err=Error(None,"E_NAME","Use ASCII identifiers.")
                err.info.update(line=tok.start[0],column=tok.start[1]+1,
                                end_line=tok.end[0],end_column=tok.end[1]+1)
                if path:
                    err.info["file"]=str(path)
                raise err
    lines = source.replace("\r\n","\n").replace("\r","\n").split("\n")
    for node in A.walk(mod):
        if hasattr(node, "lineno"):
            node.source_lines, node.source_file = lines, str(path) if path else None
    return mod


def signatures(nodes,layouts):
    funcs = {}
    constants = {}
    class Expand(A.NodeTransformer):
        def visit_Name(self,x):
            if x.id in constants:
                if not isinstance(x.ctx,A.Load):
                    raise Error(x,"E_CONST","Constants are immutable.")
                return located(A.Constant(constants[x.id]),x)
            return x
    for f in nodes:
        if isinstance(f,A.Assign) and len(f.targets)==1 and name(f.targets[0]).isupper():
            k = ident(f,name(f.targets[0]))
            if k in funcs:
                raise Error(f,"E_CONST","A constant cannot shadow a function.")
            if k in layouts:
                raise Error(f,"E_DUP",f"Constant conflicts with record {k}.")
            if k in constants or not isinstance(f.value,A.Constant) or type(f.value.value) not in (int,float,str):
                raise Error(f,"E_CONST","Use unique uppercase names for literal constants.")
            constants[k]=f.value.value
            continue
        if isinstance(f,A.FunctionDef):
            if f.name in constants or any(a.arg in constants for a in f.args.args):
                raise Error(f,"E_CONST","A constant cannot be shadowed.")
            Expand().visit(f)
        fn = signature(f,layouts)
        if f.name in funcs:
            raise Error(f, "E_DUP", "Duplicate function name.")
        funcs[f.name] = fn
    return funcs


def parse(source, path=None, *, interface=False):
    from projects import resolve
    return resolve(source, path, interface)
