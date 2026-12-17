"""Fixed common subset for blind notation trials. No expression execution by Python."""
import ast
import hashlib
from pathlib import Path
import re
import sys
import operator

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"bench/notation"))
from probe import combine, expression, parse, build

MODES=("ordinary","grouped","ternary","formula","postfix","braces","prefix")
MODELS=("astra","sol")
MASK=2**32-1
# Each item declares name, ordered operands, store, brief, canonical AST spelling.
A=[
 ("skew","yx",0,"sum y minus three times x","y-3*x"),
 ("twist","x",1,"map x rotated right 9 bits","(x>>9)|(x<<23)"),
 ("near","xyk",0,"count lanes where (x xor y) is strictly below k","(x^y)<k"),
 ("split","xyk",1,"map y minus x if y is at least k, otherwise x shifted left by y","y-x if y>=k else x<<y"),
 ("bend","yxk",1,"map (y plus k) xor (x shifted right by k)","(y+k)^(x>>k)"),
 ("charge","xyk",0,"sum three times y if x exceeds k, otherwise x minus y","3*y if x>k else x-y"),
 ("mend","xyk",1,"repair starter. Map k minus x if x is below k, otherwise zero. Keep unused y","k-x if x<k else 0"),
]
B=[
 ("skew","yx",0,"edit. Sum y times (x plus 5) only where y is below x, else zero","y*(x+5) if y<x else 0"),
 ("bend","yxk",1,"edit. Ignore x but retain it. Map y xor (y shifted left by k)","y^(y<<k)"),
 ("split","xyk",1,"edit. Map the smaller of x and y, then xor that result with k","(x if x<y else y)^k"),
 ("band","uvk",0,"count lanes where both u and v exceed k","(u>k)&(v>k)"),
 ("carry","vu",1,"map 1 when adding u to v would overflow an unsigned word, else 0","(u+v)<v"),
 ("pack","uv",1,"map a word with the low 16 bits of v in its high half and the high 16 bits of u in its low half","(v<<16)|(u>>16)"),
 ("cost","vuk",0,"sum v minus (u times k) if u differs from k, otherwise v shifted left by 3","v-u*k if u!=k else v<<3"),
]
START=("mend","xyk",1,"","x-k if y<k else k")
EXAMPLES=[("dot","ab",0,"","a*b"),("cap","abk",1,"","b if a>k else a+1")]
BIN={ast.Add:("+",operator.add),ast.Sub:("-",operator.sub),ast.Mult:("*",operator.mul),
     ast.BitXor:("^",operator.xor),ast.BitOr:("|",operator.or_),ast.BitAnd:("&",operator.and_),
     ast.LShift:("<<",lambda a,b:a<<(b&31)),ast.RShift:(">>",lambda a,b:a>>(b&31)),
     ast.Lt:("<",operator.lt),ast.Gt:(">",operator.gt),ast.LtE:("<=",operator.le),
     ast.GtE:(">=",operator.ge),ast.Eq:("==",operator.eq),ast.NotEq:("!=",operator.ne)}


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def render(tree,mode,values=None):
    if isinstance(tree,ast.Name):
        return tree.id if values is None else values[tree.id]
    if isinstance(tree,ast.Constant) and type(tree.value)==int and 0<=tree.value<=MASK:
        return str(tree.value) if values is None else tree.value
    if isinstance(tree,ast.IfExp):
        op="?"
        args=[tree.test,tree.body,tree.orelse]
    elif isinstance(tree,ast.Compare) and len(tree.ops)==1:
        op,fn=BIN[type(tree.ops[0])]
        args=[tree.left,tree.comparators[0]]
    elif isinstance(tree,ast.BinOp):
        op,fn=BIN[type(tree.op)]
        args=[tree.left,tree.right]
    else:
        raise ValueError("expression")
    parts=[render(x,mode,values) for x in args]
    if values is not None:
        if op=="?":
            return parts[1] if parts[0] else parts[2]
        return fn(*parts)&MASK
    if mode=="prefix":
        return "(" + ("if" if op=="?" else op)+" "+" ".join(parts)+")"
    if mode=="postfix":
        return " ".join(parts+[op])
    if op=="?" and mode in ("braces","ternary"):
        return f"({parts[0]}?{parts[1]}:{parts[2]})"
    if op=="?" and mode=="formula":
        return "if("+",".join(parts)+")"
    return combine(op,parts)


def line(mode,row):
    name,roles,store,_,src=row
    body=render(ast.parse(src,mode="eval").body,mode)
    if mode not in ("ordinary","braces"):
        return name+" "+roles+(":=" if store else "=")+body
    args=",".join((["o"] if store else [])+["k:u32" if x=="k" else x for x in roles])
    if mode=="braces":
        return f"fn {name}({args})"+("{o="+body+"}" if store else "{return sum("+body+")}")
    return f"def {name}({args}):"+("store(o,"+body+")" if store else "return sum("+body+")")


def infix(text,mode):
    # Rebuild nested conditionals before checking the shared infix expression.
    while "(" in text:
        m=re.search(r"(?:\bif\s*)?\(([^()]*)\)",text)
        if not m:
            raise ValueError("parentheses")
        body=m[1]
        if m[0].startswith("if"):
            if mode!="formula":
                raise ValueError("conditional")
            body=combine("?",body.split(","))
        elif "?" in body:
            body=expression("equation",body)
        text=text[:m.start()]+"["+body.replace("(","[").replace(")","]")+"]"+text[m.end():]
    if "?" in text:
        text=expression("equation",text)
    return text.replace("[","(").replace("]",")")


def decode(mode,row,s):
    name,roles,store,_,_=row
    if not s.isascii() or len(s)>500 or not re.fullmatch(r"[a-z0-9_ \t{}():=,+*^&|<>!?-]+",s):
        raise ValueError("characters")
    if mode=="ordinary":
        src=s.strip()
    else:
        if mode=="braces":
            m=re.fullmatch(r"fn\s+(\w+)\s*\(([^()]*)\)\s*\{\s*(.*?)\s*\}",s.strip())
            if not m:
                raise ValueError("declaration")
            nm,args,body=m.groups()
            m=re.fullmatch(r"o\s*=\s*(.+)" if store else r"return\s+sum\s*\((.*)\)",body)
            if not m:
                raise ValueError("result")
            expr=m[1]
        else:
            m=re.fullmatch(r"(\w+)\s+([a-z]+)\s*(:=|=)\s*(.+)",s.strip())
            if not m:
                raise ValueError("declaration")
            nm,rs,op,expr=m.groups()
            if rs!=roles or (op==":=")!=bool(store):
                raise ValueError("signature")
            args=",".join((["o"] if store else [])+["k:u32" if r=="k" else r for r in rs])
        if mode in ("prefix","postfix"):
            expr=expression(mode,expr)
        elif mode!="grouped":
            if re.search(r"\belse\b",expr) or (mode=="formula" and "?" in expr):
                raise ValueError("conditional")
            expr=infix(expr,mode)
        src=f"def {nm}({args}):"+("store(o,"+expr+")" if store else "return sum("+expr+")")
    prog=parse(src+"\n")
    if list(prog)!=[name]:
        raise ValueError("name")
    f=prog[name]
    if (not f.kernel or f.output!=("o" if store else "") or
        list(f.args)!=list(("o" if store else "")+roles) or any(
        t!={"o":"Out:u32","k":"u32"}.get(p,"In:u32") for p,t in f.args.items())):
        raise ValueError("signature")
    render(f.tree,"ordinary")
    return src,f.tree


def decode_safe(mode,row,s):
    try:
        return decode(mode,row,s)
    except (ValueError,SyntaxError,KeyError,IndexError,RecursionError,build.Error) as e:
        msg=str(e)
        return None,msg if msg in ("characters","declaration","conditional","signature","result","name","expression") else "syntax"


def value(name,x,y,k):
    # Independent reference, including scalar named k and arrays x/u and y/v.
    if name=="skew": return (y-3*x)&MASK
    if name=="twist": return ((x>>9)+((x&511)<<23))&MASK
    if name=="near": return int((x^y)<k)
    if name=="split": return (y-x if y>=k else x<<(y%32))&MASK
    if name=="bend": return ((y+k)&MASK)^(x>>(k%32))
    if name=="charge": return (3*y if x>k else x-y)&MASK
    if name=="mend": return max(k-x,0)
    if name=="Bskew": return (y*(x+5) if x>y else 0)&MASK
    if name=="Bbend": return y^((y<<(k%32))&MASK)
    if name=="Bsplit": return min(x,y)^k
    if name=="Bband": return int(min(x,y)>k)
    if name=="Bcarry": return int(x+y>MASK)
    if name=="Bpack": return (y%65536)*65536+x//65536
    if name=="Bcost": return (y-x*k if k!=x else 8*y)&MASK
    raise ValueError(name)
