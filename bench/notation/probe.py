"""Small syntax screen for the six archived u32 kernels. No new compiler grammar."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LANES = HERE.parent/"lanes"
sys.path.insert(0, str(HERE.parents[1]))
from agent.dense import parse, unpack
from agent.implicit import expand
import build

# Exact samples, not a syntax generator or a proposed universal vocabulary.
SAMPLES = {
    "braces": """fn rot(o,a){o=a<<7|a>>25}
fn hits(a,k:u32){return sum(a>k)}
fn maximum(o,a,b){o=a>b?a:b}
fn mixbits(o,a){o=(a^a>>16)*7}
fn choose(o,a,b,k:u32){o=a<=k?b:a>>k}
fn vary(o,a,b){o=a<<b}
""",
    "equation": """rot(a):=a<<7|a>>25
hits(a,k:u32)=a>k
maximum(a,b):=a>b?a:b
mixbits(a):=(a^a>>16)*7
choose(a,b,k:u32):=a<=k?b:a>>k
vary(a,b):=a<<b
""",
    "prefix": """(map rot (a) (| (<< a 7) (>> a 25)))
(sum hits (a k:u32) (> a k))
(map maximum (a b) (if (> a b) a b))
(map mixbits (a) (* (^ a (>> a 16)) 7))
(map choose (a b k:u32) (if (<= a k) b (>> a k)))
(map vary (a b) (<< a b))
""",
    "postfix": """rot a := a 7 << a 25 >> |
hits a k:u32 = a k >
maximum a b := a b > a b ?
mixbits a := a a 16 >> ^ 7 *
choose a b k:u32 := a k <= b a k >> ?
vary a b := a b <<
""",
}
OPS = {"+", "-", "*", "&", "|", "^", "<<", ">>", "<", ">", "<=", ">=", "==", "!="}


def atom(s):
    if not re.fullmatch(r"[a-z][a-z0-9_]*|[0-9]+",s):
        raise ValueError(s)
    return s


def combine(op, args):
    if op in OPS and len(args)==2:
        return f"({args[0]}{op}{args[1]})"
    if op in ("if","?") and len(args)==3:
        return f"({args[1]} if {args[0]} else {args[2]})"
    raise ValueError((op,args))


def prefix(tokens):
    if not tokens:
        raise ValueError("missing operand")
    x=tokens.pop()
    if x!="(":
        return atom(x)
    if not tokens:
        raise ValueError("missing operator")
    op=tokens.pop()
    args=[prefix(tokens) for _ in range(3 if op=="if" else 2)]
    if not tokens or tokens.pop()!=")":
        raise ValueError("missing close")
    return combine(op,args)


def expression(mode, text):
    if mode=="prefix":
        tokens=re.findall(r"[()]|[^() ]+",text)[::-1]
        value=prefix(tokens)
        if tokens:
            raise ValueError(tokens)
        return value
    if mode=="postfix":
        stack=[]
        for x in text.split():
            if x in OPS or x=="?":
                n=3 if x=="?" else 2
                stack[-n:]=[combine(x,stack[-n:])]
            else:
                stack.append(atom(x))
        if len(stack)!=1:
            raise ValueError(stack)
        return stack[0]
    if mode=="formula" and text.startswith("if(") and text.endswith(")"):
        return combine("if",text[3:-1].split(","))
    if "?" in text:
        cond,rest=text.split("?")
        a,b=rest.split(":")
        return combine("?",[cond,a,b])
    return text


def translate(mode, line):
    if mode=="prefix":
        op,name,args,expr=re.fullmatch(r"\((map|sum) (\w+) \(([^()]+)\) (.+)\)",line).groups()
        args=args.split()
        store=op=="map"
    elif mode=="postfix":
        name,args,op,expr=re.fullmatch(r"(\w+) (.+?) (:=|=) (.+)",line).groups()
        args=args.split()
        store=op==":="
    elif mode=="equation":
        name,args,op,expr=re.fullmatch(r"(\w+)\(([^()]*)\)(:=|=)(.+)",line).groups()
        args=args.split(",")
        store=op==":="
    elif mode=="braces":
        name,args,body=re.fullmatch(r"fn (\w+)\(([^()]*)\)\{(.+)\}",line).groups()
        args=args.split(",")
        store=body.startswith("o=")
        if store and args.pop(0)!="o":
            raise ValueError(line)
        expr=body[2:] if store else re.fullmatch(r"return sum\((.+)\)",body).group(1)
    else:
        raise ValueError(mode)
    value=expression(mode,expr)
    signature=",".join((["o"] if store else [])+args)
    result=f"store(o,{value})" if store else f"return sum({value})"
    return f"def {name}({signature}):{result}",expr


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def measure():
    rows=json.loads((LANES/"inputs.json").read_bytes())
    raw={k:"".join(row[i]+"\n" for row in rows.values())
         for k,i in (("ordinary",1),("dense",2),("grouped",4))}
    raw.update(SAMPLES)
    sources={"ordinary":raw["ordinary"],"dense":unpack(raw["dense"]),
             "grouped":expand(raw["grouped"],declared=True)}
    exprs={}
    for mode,s in SAMPLES.items():
        statements,expressions=zip(*(translate(mode,line) for line in s.splitlines()))
        sources[mode]="\n".join(statements)+"\n"
        exprs[mode]=list(expressions)
    exprs["ordinary"]=[re.fullmatch(r".*?(?:store\(o,|return sum\()(.+)\)",s).group(1)
                       for s in raw["ordinary"].splitlines()]
    exprs["dense"]=exprs["grouped"]=exprs["ordinary"]
    # Hold the declaration fixed. Count complete modules so token merges across
    # the operator boundary are included. Keep input order even if unused.
    formula=list(exprs["equation"])
    formula[2]="if(a>b,a,b)"
    formula[4]="if(a<=k,b,a>>k)"
    for op,mode in [("ternary","equation"),("formula","formula"),("prefix","prefix"),("postfix","postfix")]:
        key="grouped_"+op
        exprs[key]=formula if mode=="formula" else exprs[mode]
        lines=[]
        for old,x in zip(raw["grouped"].splitlines(),exprs[key],strict=True):
            lines.append(old.split("=",1)[0]+"="+x)
        raw[key]="".join(line+"\n" for line in lines)
        normalized=[]
        for line in lines:
            head,text=line.split("=",1)
            normalized.append(head+"="+expression(mode,text))
        sources[key]=expand("\n".join(normalized),declared=True)
    if len({ast.dump(ast.parse(s)) for s in sources.values()})!=1:
        raise ValueError("AST mismatch")
    programs=[parse(s) for s in sources.values()]
    headers={build.header(p) for p in programs}
    if len(headers)!=1:
        raise ValueError("header mismatch")
    header=headers.pop()
    js="""const tok=require("js-tiktoken"),s=JSON.parse(require("fs").readFileSync(0,"utf8"));
    const out={}; for(const key of ["o200k_base","cl100k_base"]){
      const enc=tok.getEncoding(key);
      out[key]=Object.fromEntries(Object.entries(s).map(([k,arr])=>[k,arr.map(x=>enc.encode(x).length)]))}
    console.log(JSON.stringify(out))"""
    texts={k:[s,*s.splitlines(keepends=True),*exprs[k]] for k,s in raw.items()}
    counts=json.loads(sp.check_output(["node","-e",js],input=json.dumps(texts).encode()))
    report=dict(names=list(rows),sources=raw,expressions=exprs,header=digest(header),tokens={},routes={})
    for key,items in counts.items():
        report["tokens"][key]={k:dict(module=v[0],lines=v[1:7],isolated_expressions=v[7:])
                               for k,v in items.items()}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/"api.h").write_text(header)
        for tag,target,backend in (("x86","x86-64","gcc"),("portable","portable","gcc"),
                                   ("arm","aarch64","gcc"),("avx","avx2","gcc"),("direct","avx2","direct")):
            outputs={build.assemble(p,backend,target,4)[0] for p in programs}
            if len(outputs)!=1:
                raise ValueError(tag+" assembly mismatch")
            asm=outputs.pop()
            (d/"kernel.s").write_text(asm)
            runner=build.runner(target)
            sp.run([build.compiler(target),"-O2",*(["-static"] if runner else []),"-I",d,
                    LANES/"check.c",d/"kernel.s","-o",d/"test"],check=True)
            result=sp.check_output([*runner,d/"test"],text=True).strip()
            if result!="18576 correct calls":
                raise ValueError(result)
            report["routes"][tag]=dict(assembly=digest(asm),oracle=result)
    return report


if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
