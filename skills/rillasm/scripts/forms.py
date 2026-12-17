"""Lossless source forms for agent context and review. Always re-check the lowering."""
import ast as A
import io
import tokenize
from language import Error, parse


def signature(funcs):
    return ([r.definition() for r in funcs.layouts.values()],
            [(f.proto(),tuple(f.args.items()),f.kernel,f.body) for f in funcs.values()])


def expand(source, funcs):
    tree=A.parse(source)
    class Explicit(A.NodeTransformer):
        def visit_FunctionDef(self,node):
            self.fn=funcs[node.name]
            node.returns=A.Name(self.fn.ret,A.Load())
            if self.fn.kernel:
                node.decorator_list=[A.Name("kernel",A.Load())]
            for a in node.args.args:
                if not a.annotation:
                    if self.fn.args[a.arg]=="u64":
                        a.annotation=A.Name("u64",A.Load())
                        continue
                    kind,scalar=self.fn.args[a.arg].split(":")
                    a.annotation=A.Subscript(A.Name(kind,A.Load()),A.Name(scalar,A.Load()),A.Load())
            return self.generic_visit(node)

        def visit_Assign(self,node):
            if not isinstance(node.targets[0],A.Name) or not hasattr(self,"fn"):
                return node
            t=self.fn.inferred.get((node.lineno,node.col_offset))
            if t:
                return A.copy_location(A.AnnAssign(node.targets[0],A.Name(t,A.Load()),node.value,1),node)
            return node

        def visit_AugAssign(self,node):
            if not isinstance(node.target,A.Name):
                return node  # Expanding would repeat the index and lose load ordering.
            return A.copy_location(A.Assign([node.target],A.BinOp(node.target,node.op,node.value)),node)

    result=A.unparse(A.fix_missing_locations(Explicit().visit(tree)))+"\n"
    if signature(parse(result))!=signature(funcs):
        raise Error(None,"E_FORM","Expansion changed the lowering.")
    return result


def tighten(code):
    out=[]
    prev=None
    word=(tokenize.NAME,tokenize.NUMBER,tokenize.STRING)
    for t in tokenize.generate_tokens(io.StringIO(code).readline):
        if t.type in (tokenize.NL,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER,tokenize.COMMENT):
            continue
        if t.type==tokenize.NEWLINE:
            out.append("\n")
            prev=None
            continue
        if prev is None:
            out.append(" "*(t.start[1]//4))
        elif (prev.type in word and t.type in word) or (prev.type==tokenize.OP and t.type==tokenize.OP
                and prev.string+t.string in tokenize.EXACT_TOKEN_TYPES):
            out.append(" ")
        out.append(t.string)
        prev=t
    return "".join(out)


def compact(source, funcs):
    tree=A.parse(source)
    expected=signature(funcs)
    def agrees(code):
        try:
            return signature(parse(code))==expected
        except (Error,SyntaxError,RecursionError,ValueError):
            return False

    for f in tree.body:
        if not isinstance(f,A.FunctionDef):
            continue
        sig=funcs[f.name]
        if sig.kernel and all(t.split(":")[-1]=="u32" for t in sig.args.values()):
            f.decorator_list=[]
            f.returns=None
            for arg in f.args.args:
                if ":" in sig.args[arg.arg]:
                    arg.annotation=None
        elif not sig.kernel:
            if sig.ret=="void" or f.name=="main":
                f.returns=None
            for arg in f.args.args:
                if sig.args[arg.arg]=="u64":
                    arg.annotation=None
    class Short(A.NodeTransformer):
        def visit_Assign(self,node):
            val=node.value
            if (isinstance(node.targets[0],A.Name) and isinstance(val,A.BinOp)
                    and isinstance(val.left,A.Name) and node.targets[0].id==val.left.id):
                return A.copy_location(A.AugAssign(node.targets[0],val.op,val.right),node)
            return node
    tree=Short().visit(tree)
    # Try removing each local annotation. Retain every one that influences semantics.
    for node in list(A.walk(tree)):
        for field in ("body","orelse"):
            seq=getattr(node,field,None)
            if not isinstance(seq,list):
                continue
            for i,st in enumerate(seq):
                if isinstance(st,A.AnnAssign) and st.value is not None and isinstance(st.annotation,A.Name):
                    seq[i]=A.copy_location(A.Assign([st.target],st.value),st)
                    if not agrees(A.unparse(tree)):
                        seq[i]=st
    rendered=A.unparse(tree)+"\n"
    for candidate in (tighten(rendered),rendered):
        if agrees(candidate):
            return candidate
    raise Error(None,"E_FORM","Cannot compact this program without changing its lowering.")


def inline(code):
    """Fold adjacent simple statements and leaf suites in already tightened source."""
    tree=A.parse(code)
    lines=code.split("\n")
    simple=(A.Assign,A.AnnAssign,A.AugAssign,A.Expr,A.Return,A.Break,A.Continue)
    for node in A.walk(tree):
        for field in ("body","orelse"):
            seq=getattr(node,field,None)
            if not isinstance(seq,list):
                continue
            prev=0
            for st in seq:
                if not isinstance(st,simple) or st.lineno!=st.end_lineno:
                    prev=0
                    continue
                i=st.lineno-1
                # A nonempty suite only inlines when every statement fits on that line.
                if (st is seq[0] and i and lines[i-1].endswith(":") and
                        all(isinstance(s,simple) and s.lineno==s.end_lineno for s in seq)):
                    prev=i
                if prev:
                    tail=lines[prev-1]
                    lines[prev-1]=tail+("" if tail.endswith(":") else ";")+lines[i].lstrip(" ")
                    lines[i]=""
                else:
                    prev=i+1
    candidate="\n".join(line for line in lines if line)+"\n"
    try:
        if A.dump(A.parse(candidate))==A.dump(tree):
            return candidate
    except (SyntaxError,ValueError,RecursionError):
        pass
    return code
