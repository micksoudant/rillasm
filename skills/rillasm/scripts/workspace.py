"""Small project and agent interface. Only the test operation runs a program."""
import ast
import json
from pathlib import Path
import subprocess
from language import Error, syntax

MANIFEST="rill.json"


def unique_fields(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError(f"Duplicate project field {key!r}.")
        result[key]=value
    return result


def text(value):
    if not isinstance(value,str):
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return True


def project(path):
    base=Path(path)
    config=base/MANIFEST if base.is_dir() else base
    if config.name!=MANIFEST or config.is_symlink() or not config.is_file():
        raise Error(None,"E_PROJECT","Specify a .rill file, project directory or rill.json.")
    try:
        data=json.loads(config.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (OSError,ValueError,RecursionError) as e:
        raise Error(None,"E_PROJECT",str(e),"Use a rill.json with version 1 and an entry file.") from None
    if (not isinstance(data,dict) or set(data)-{"version","entry","tests"} or
            type(data.get("version")) is not int or data["version"]!=1):
        raise Error(None,"E_PROJECT","Expected {version:1, entry, tests?}.")
    entry=data.get("entry")
    if (not text(entry) or "\0" in entry or not entry.endswith(".rill") or Path(entry).name!=entry
            or (config.parent/entry).is_symlink() or not (config.parent/entry).is_file()):
        raise Error(None,"E_PROJECT","entry must be a regular sibling .rill file.")
    cases=data.get("tests",[])
    if not isinstance(cases,list):
        raise Error(None,"E_PROJECT","tests must be a list.")
    for i,c in enumerate(cases):
        if (not isinstance(c,dict) or set(c)-{"stdin","stdout","exit","args"} or
                not text(c.get("stdin","")) or not text(c.get("stdout"))
                or type(c.get("exit",0)) is not int or not 0<=c.get("exit",0)<=255
                or not isinstance(c.get("args",[]),list)
                or not all(text(a) and "\0" not in a for a in c.get("args",[]))):
            raise Error(None,"E_PROJECT",f"Invalid case {i}. Use stdout and optional stdin, args and exit.")
    return str(config.parent/entry),cases,config


def tests(runner,exe,cases,cwd):
    for i,case in enumerate(cases):
        try:
            p=subprocess.run([*runner,exe,*case.get("args",[])],cwd=cwd,
                input=case.get("stdin","").encode(),capture_output=True,timeout=10)
        except subprocess.TimeoutExpired:
            raise Error(None,"E_TIMEOUT",f"Case {i} exceeded ten seconds.") from None
        if p.returncode!=case.get("exit",0) or p.stdout!=case["stdout"].encode():
            raise Error(None,"E_TEST",f"Case {i} returned {p.returncode}, stdout {p.stdout[:128]!r}.",
                        f"Expected exit {case.get('exit',0)}, stdout {case['stdout'].encode()[:128]!r}.")
    return len(cases)


def symbols(funcs,query):
    result={}
    for key,f in funcs.items():
        if query and key!=query and f.node.name!=query:
            continue
        def display(t):
            if t.startswith("Span$"):
                return "Span["+funcs.layouts[t[5:]].name+"]"
            return t.replace(":","[")+("]" if ":" in t else "")
        result[key]=dict(file=f.node.source_file,line=f.node.lineno,args={k:display(t) for k,t in f.args.items()},
                         order=list(f.args),returns=f.ret,kernel=f.kernel,export=f.export)
        identities={k:p.layout.key for k,p in f.params.items() if p.layout}
        if identities:
            result[key]["layouts"]=identities
    for layout in funcs.layouts.values():
        if not query or query in (layout.name,layout.key):
            result[layout.key]=dict(file=layout.file,line=layout.line,fields=layout.fields,
                                    offsets=layout.offsets,stride=layout.stride,export=layout.export)
    if query and not result:
        raise Error(None,"E_SYMBOL",f"No symbol {query!r}.","Omit --name to list all.")
    return result


def format_source(source,path):
    # Reindent physical statements only. Never rewrite continuation or literal contents.
    tree=syntax(source,path)
    lines=source.split("\n")
    def block(body,depth):
        for item in body:
            row=item.lineno-1
            line=lines[row]
            if not line[:item.col_offset].strip():
                lines[row]="    "*depth+line.lstrip(" \t")
            for dec in getattr(item,"decorator_list",[]):
                j=dec.lineno-1
                lines[j]="    "*depth+lines[j].lstrip(" \t")
            for attr in ("body","orelse"):
                group=getattr(item,attr,None)
                if isinstance(group,list) and group:
                    block(group,depth+1)
    block(tree.body,0)
    candidate="\n".join(lines).rstrip("\n")+"\n"
    try:
        if ast.dump(syntax(candidate,path))==ast.dump(tree):
            return candidate
    except Error:
        pass
    return source.rstrip("\n")+"\n"
