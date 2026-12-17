#!/usr/bin/env python3
"""Experimental agent surface for the pinned RillASM compiler. No evaluation of source."""
import argparse
import ast
import copy
from pathlib import Path
import re
import string
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT/"skills/rillasm/scripts"))
from language import Error, parse
from forms import compact, tighten

# Header and call positions only. Ordinary variables keep the same namespace.
HEADS = ("elif", "if", "else", "while", "for", "return")
CALLS = ("u64", "i64", "load64", "save64", "load32", "save32")
DIALECTS = {"ascii": (("??", "?", ":", "!", "@", "="), "UILSRT"),
            "han": (tuple("再如别当每回"), "无整取存读写")}
IDENT = r"[A-Za-z_][A-Za-z_0-9]*"
QUOTED = re.compile(r"""('(?:[^'\\\r\n]|\\.)*'|"(?:[^"\\\r\n]|\\.)*")""")
CALL = re.compile(r"(?<![A-Za-z_0-9])([A-Za-z_][A-Za-z_0-9]*|[^\x00-\x7f])(?=[ \t]*\()")


def segments(text):
    """Split only outside ordinary single-line literals. Comments are unsupported."""
    i = start = 0
    while i < len(text):
        c = text[i]
        if c in "'\"":
            hit = QUOTED.match(text, i)
            if not hit or text.startswith(c*3, i):
                raise ValueError("use a closed single-line string")
            i = hit.end()
            continue
        if c == "#":
            raise ValueError("comments are outside the dense grammar")
        if c in "{};\n":
            yield text[start:i].strip(), c
            start = i+1
        i += 1
    yield text[start:].strip(), ""


def rewrite(text, mapping):
    parts = []
    pos = 0
    for hit in QUOTED.finditer(text):
        parts.append(CALL.sub(lambda m: mapping.get(m[1], m[1]), text[pos:hit.start()]))
        parts.append(hit[0])
        pos = hit.end()
    parts.append(CALL.sub(lambda m: mapping.get(m[1], m[1]), text[pos:]))
    return "".join(parts)


def unpack(text, mode="ascii"):
    heads, codes = DIALECTS[mode]
    conv = dict(zip(codes, CALLS))
    output, stack = [], []
    def check_function(fn):
        if fn in set(DIALECTS["ascii"][1]):
            raise ValueError("reserved call name in dense syntax")
    def line(body):
        if not QUOTED.sub("", body).isascii():
            raise ValueError("unknown non-ASCII syntax outside string")
        output.append(" " * len(stack) + body)

    text=text.replace("\r\n","\n").replace("\r","\n")
    for raw, sep in segments(text):
        outside=QUOTED.sub("",raw)
        if "\\" in outside:
            raise ValueError("line continuations outside strings are unsupported")
        delimiters=[]
        for c in outside:
            if c in "([":
                delimiters.append(c)
            elif c in ")]" and (not delimiters or delimiters.pop()!={")":"(","]":"["}[c]):
                raise ValueError("unmatched delimiter")
        if delimiters:
            raise ValueError("expressions cannot cross statement boundaries")
        opening = sep == "{"
        if opening and not raw:
            if stack:
                raise ValueError("missing block header")
            line("def main():")
        elif raw:
            if not stack and not opening:
                kernel = re.fullmatch(rf"({IDENT}(?: +{IDENT}(?::{IDENT})?)+)(:=|=)(.+)", raw)
                if kernel:
                    fn, *args = kernel[1].split()
                    check_function(fn)
                    expr = rewrite(kernel[3], conv)
                    body = ("return sum("+expr+")" if kernel[2]=="=" else
                            "store("+args[0].split(":")[0]+","+expr+")")
                    line(f"def {fn}({','.join(args)}):{body}")
                    continue
                imported=re.fullmatch(rf"from +{IDENT} +import +({IDENT}(?: *, *{IDENT})*)",raw)
                if imported:
                    for key in imported[1].split(","):
                        check_function(key.strip())
                    line(raw)
                    continue
                if raw not in ("@kernel","@export") and not re.fullmatch(r"[A-Z_][A-Z_0-9]*\s*=.+", raw):
                    raise ValueError("expected constant, kernel or function")
            record = re.fullmatch(rf"class[ \t]+({IDENT})",raw)
            if opening and record:
                if stack:
                    raise ValueError("nested record")
                check_function(record[1])
                line("@record")
                line(raw+":")
            elif opening and re.match(r"def[ \t]",raw):
                if stack:
                    raise ValueError("nested function")
                fn = re.match(rf"def[ \t]+({IDENT})",raw)
                if not fn:
                    raise ValueError("expected function name")
                check_function(fn[1])
                line(raw+":")
            elif opening:
                if not stack:
                    raise ValueError("expected function")
                op = next((h for h in heads[:-1] if raw.startswith(h)), None)
                if op is None:
                    raise ValueError("unknown block header")
                key = HEADS[heads.index(op)]
                arg = rewrite(raw[len(op):].strip(), conv)
                if key=="for":
                    m = re.fullmatch(rf"({IDENT})(:| +)(.+)", arg)
                    if not m:
                        raise ValueError("expected iterator and bounds")
                    arg = m[1]+" in "+(m[3] if m[2]==":" else "range("+m[3]+")")
                if bool(arg)==(key=="else"):
                    raise ValueError("invalid block condition")
                line(key+(" "+arg if arg else "")+":")
            else:
                if raw.startswith(heads[-1]):
                    raw = "return "+raw[len(heads[-1]):].strip()
                elif re.match(r"(return|for|while|if|def|elif|else)\b",raw):
                    raise ValueError("expected dense statement prefix")
                elif re.fullmatch(IDENT+r"(\+\+|--)",raw):
                    raw = raw[:-2]+raw[-1]+"=1"
                line(rewrite(raw, conv))
        if opening:
            if len(stack)>=99:
                raise ValueError("excess nesting")
            stack.append(len(output))
        if sep=="}":
            if not stack or stack.pop()==len(output):
                raise ValueError("unmatched or empty block")
    if stack:
        raise ValueError("unclosed block")
    return "\n".join(output)+"\n"


def shrink_names(tree):
    """Injective function-local alpha renaming. Preserve parameters and exported symbols."""
    constants={n.id for top in tree.body if isinstance(top,ast.Assign)
               for n in top.targets if isinstance(n,ast.Name)}
    records={n.name for n in tree.body if isinstance(n,ast.ClassDef)}
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef):
            continue
        nodes = [x for x in ast.walk(ast.Module(body=fn.body,type_ignores=[])) if isinstance(x, ast.Name)]
        calls = {x.func.id for x in ast.walk(fn) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name)}
        taken = constants | records | {n.id for n in nodes} | {a.arg for a in fn.args.args}
        free = iter(c for c in string.ascii_letters if c not in taken)
        private = {n.id for n in nodes if isinstance(n.ctx,ast.Store) and
                   len(n.id)>1 and n.id not in records and n.id not in calls and n.id not in {a.arg for a in fn.args.args}}
        table = {}
        for n in nodes:
            if n.id in private:
                if n.id not in table:
                    table[n.id] = next(free,n.id)
                n.id = table[n.id]


def pack(source, mode="ascii", short=False):
    funcs=parse(source)
    if any(f.export for f in funcs.values()) or any(r.export for r in funcs.layouts.values()):
        raise ValueError("dense packing requires a file without exports")
    base = compact(source,funcs)
    tree = ast.parse(base)
    heads,codes = DIALECTS[mode]
    if any(isinstance(f,(ast.FunctionDef,ast.ClassDef)) and f.name in set(DIALECTS["ascii"][1]) for f in tree.body):
        raise ValueError("U I L S R T are reserved call names in dense source")
    if short:
        tree = copy.deepcopy(tree)
        shrink_names(tree)
        base = tighten(ast.unparse(tree)+"\n")
    conv = dict(zip(CALLS,codes))
    # Compact emits one statement per line with one space per level.
    lines = base.splitlines()
    depth, out = 0, []
    def close(level):
        nonlocal depth
        if level<depth:
            out.append("}"*(depth-level))
        depth=level
    def add(s):
        if out and not out[-1].endswith(("{","}")):
            out.append(";")
        out.append(s)
    i = 0
    while i<len(lines):
        raw = lines[i].lstrip(" ")
        level = len(lines[i])-len(raw)
        close(level)
        i+=1
        if raw=="def main():":
            add("{")
        elif raw=="@record":
            continue
        elif raw.startswith("class "):
            add(raw[:-1]+"{")
        elif raw.startswith("def "):
            m = re.fullmatch(r"def (\w+)\(([^()]*)\):",raw)
            body = lines[i].strip() if i<len(lines) else ""
            solo = i+1==len(lines) or (i+1<len(lines) and not lines[i+1].startswith(" "))
            if m and solo and m[2] and "[" not in m[2]:
                dest = m[2].split(",")[0].split(":")[0]
                prefix = "return sum(" if body.startswith("return sum(") else "store("+dest+","
                if body.startswith(prefix) and body.endswith(")"):
                    op = "=" if prefix=="return sum(" else ":="
                    add(m[1]+" "+m[2].replace(","," ")+op+rewrite(body[len(prefix):-1],conv))
                    i+=1
                    continue
            add(raw[:-1]+"{")
        elif raw.endswith(":"):
            header=raw[:-1]
            m=re.fullmatch(r"for (\w+) in (.+)",header)
            if m:
                seq=m[2]
                bounds=" "+seq[6:-1] if seq.startswith("range(") and seq.endswith(")") else ":"+seq
                add(heads[4]+m[1]+rewrite(bounds,conv)+"{")
            else:
                k=next(k for k in HEADS[:4] if re.match(k+r"\b",header))
                add(heads[HEADS.index(k)]+rewrite(header[len(k):].strip(),conv)+"{")
        else:
            if re.match(r"return\b",raw):
                raw=heads[-1]+raw[6:].strip()
            elif re.fullmatch(IDENT+r"[+-]=1",raw):
                raw=raw[:-3]+raw[-3]*2
            add(rewrite(raw,conv))
    close(0)
    result="".join(out)+"\n"
    restored=unpack(result,mode)
    if ast.dump(ast.parse(restored))!=ast.dump(tree):
        raise ValueError("dense transformation changed syntax tree")
    check=parse(restored)
    # The C prototype alone erases the Span element layout.
    def interface(program):
        return [(name,tuple(f.args.items()),f.ret,f.kernel) for name,f in program.items()]
    if interface(check)!=interface(funcs):
        raise ValueError("dense transformation changed a typed signature")
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["pack","unpack","check","asm","build"])
    parser.add_argument("file",type=Path)
    parser.add_argument("-o","--output",type=Path)
    parser.add_argument("--target",default="x86-64",choices=["x86-64","avx2","portable","native","dispatch"])
    parser.add_argument("--mode",choices=DIALECTS,default="ascii")
    parser.add_argument("--short",action="store_true",help="shorten local variables during packing")
    a=parser.parse_args()
    try:
        dest=a.output or (Path("a.out") if a.command=="build" else None)
        if dest and (dest.resolve()==a.file.resolve() or (dest.exists() and dest.samefile(a.file))):
            raise ValueError("output would overwrite input")
        if a.short and a.command!="pack":
            raise ValueError("--short applies to pack")
        text=a.file.read_text(encoding="utf-8")
        if a.command=="pack":
            result=pack(text,a.mode,a.short)
        else:
            result=unpack(text,a.mode)
            parse(result)
            if a.command!="unpack":
                with tempfile.TemporaryDirectory() as d:
                    src=Path(d)/"expanded.rill"
                    src.write_text(result,encoding="utf-8")
                    cmd=[sys.executable,ROOT/"skills/rillasm/scripts/rill.py",a.command,src,"--target",a.target]
                    if a.output: cmd+=["-o",a.output]
                    return subprocess.run(cmd).returncode
        if a.output: a.output.write_text(result,encoding="utf-8")
        else: sys.stdout.write(result)
    except Error as e:
        print(e.info["code"],e.info["message"],file=sys.stderr)
        return 1
    except (ValueError,SyntaxError,OSError,RecursionError) as e:
        print(str(e),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
