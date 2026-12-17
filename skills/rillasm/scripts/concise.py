"""Opt-in short CLI responses. Full schema 1 responses stay independent."""
from pathlib import Path
from language import Error


def signature(key, fn):
    def kind(slot):
        if slot.layout:
            return f"Span[{slot.layout.key}]"
        if slot.array:
            return f"{slot.kind}[{slot.element}]"
        return slot.type

    params=",".join(f"{n}:{kind(p)}" for n,p in fn.params.items())
    return f"{key}({params})->{fn.ret}"


def display_path(path):
    value=str(path)
    if Path(value).is_absolute():
        try:
            value=str(Path(value).relative_to(Path.cwd()))
        except (OSError,ValueError):
            pass
    return value if value.isprintable() and ":" not in value else repr(value)


def diagnostic(error):
    info=error.info
    file=display_path(info["file"])
    line,col=info["line"],info["column"]
    end=(str(info["end_line"])+":" if info["end_line"]!=line else "")+str(info["end_column"])
    message=info["message"]
    if hasattr(error,"callee"):
        fn=error.callee
        key=f"{fn.module}.{fn.node.name}" if fn.module else fn.node.name
        message="positional "+signature(key,fn)
    if info["hint"]:
        message+=" "+info["hint"]
    return f'{file}:{line}:{col}-{end} {info["code"]} {message}'


def declarations(funcs, table):
    lines=[]
    for key,entry in table.items():
        flags="export " if entry["export"] else ""
        if "fields" in entry:
            fields=",".join(f'{n}:{t}@{entry["offsets"][n]}' for n,t in entry["fields"].items())
            text=f'{key}{{{fields}}}/{entry["stride"]}'
        else:
            if entry["kernel"]:
                flags+="kernel "
            text=signature(key,funcs[key])
        lines.append(f'{display_path(entry["file"])}:{entry["line"]} {flags}{text}\n')
    return "".join(lines)


# Topic names do not overlap intrinsic names. Use signatures.txt as the authority for calls.
TOPICS={
    "speed":r"""Measure on representative inputs. Integer comparison yields 0 or 1. Try n+=x>p or n=(n+1)*(x>=128) for unpredictable resets. Both sides of * execute. Keep guards for traps and effects.
For noninteractive output call batch() in main then emit(n,"\n") repeatedly. print flushes. batch(0) flushes before interaction. Traps may lose pending output. Use chunks(65536) for bounded input, slurp() for whole input.""",
    "min":"""Use x if x<y else y for min, x if x>y else y for max. Bind effectful operands once first.""",
    "types":"""u8 u16 u32 u64 i32 i64 f32 f64 text buf v64. Block locals inferred on first assignment. No shadowing. Integers wrap, no implicit widening. Untyped ordinary parameters and unconstrained integers default u64, decimals f64. Use n:u8=0 and u64(n). Omitted return type is void for ordinary procedures, u32 for main and shorthand sum kernels. Split dependent effects.""",
    "loops":"""Python indentation. if/elif/else, while, break, continue, and/or/not, no chained comparisons. for i in range(start,end,step): positive u64 step, exclusive end. for x in b: on named buf or text yields u8. Declare carried state before loop.""",
    "io":"""def main():
 n=0
 for b in chunks(4096): n+=count(b,10)
 print(n)
 return 0
print adds LF. write(b) raw. emit(text,integer,buf,...) concatenates. b=slurp() reads remaining bytes. for b in records(n): yields LF batches and possible unterminated tail.""",
    "bytes":"""b=buffer(n) zeroed mutable buf. len(b) u64. b[i] u8. slice(b,start,n) borrows. copy(dst,pos,src,start,n) permits overlap. count(b,x) counts byte x. find(b,start,end,x) returns index or end. Buffers cannot escape owner or iteration.""",
    "wire":"""load16(b,pos) little endian u16, be16(b,pos) big endian. Also 32/64. save16(b,pos,value) little endian, also 32/64. Unaligned u64 byte offsets. Out of bounds traps.""",
    "record":"""@record
class Stat:
 n:u64
def inc(a:Span[Stat]):
 a[0].n+=1
Construct s=Stat() or a=Stat(n) zeroed. span(a,start,count) borrows in elements. No escaping. Export with @export above @record.""",
    "modules":"""from file import f
Import first. file.rill must be a regular sibling. Mark imported declaration:
@export
def f(x:u8)->u64:return u64(x)
No aliases or cycles. Calls positional. Query project declarations with rill symbols . -q --name f.""",
    "kernel":"""def dot(a,b):return sum(a*b)
def mix(out,a,k:u32):store(out,a*k)
Untyped array parameters are In[u32] or Out[u32]. Pass same-length named arrays, outputs disjoint. Arithmetic wraps. No explicit length in RillASM calls.""",
    "arrays":"""a:Buf[u32]=zeros(16) local array, positive literal size. In[u32] read only, Out[u32] write only. for i in range(len(a)):a[i]=u32(i)""",
    "project":"""rill.json beside main.rill:
{"version":1,"entry":"main.rill","tests":[{"stdin":"a\\n","stdout":"1\\n"}]}
rill check . -q validates. rill test . -q runs trusted cases. rill build . -o app links.""",
    "repair":"""RillASM. Patch only the fault. Calls positional. R(n) allocates n zeroed records, R(1) has index 0. Cast mixed widths. rill ref lists topics.""",
    "edit":"""rill edit FILE [--name f] prints revision then function (default main). Repeat with --apply REV and stdin indented body or JSON [[old,new],...] with unique matches. Rechecks and replaces trusted source. Run tests separately.""",
    "cli":"""rill COMMAND [file|project|-]. Default project . Use check, symbols [--name f], build [-o app], test with -q for short replies or --json for schema 1. run FILE --args ... executes. asm, header, c, fmt, compact [-q], expand print text. edit [--name f] inspects, --apply REV replaces. tune measures x86 AVX2 kernels.""",
}


def reference(query):
    if query==".":
        return "rill ref NAME[,NAME...] for built-ins or topics: start max "+" ".join(TOPICS)+"\n"
    path=Path(__file__).resolve().parents[1]/"references/signatures.txt"
    entries={}
    for line in path.read_text(encoding="utf-8").splitlines():
        key,sep,_=line.partition("(")
        if sep and key.isidentifier():
            entries.setdefault(key,[]).append(line)
    entries["max"]=[TOPICS["min"]]
    entries["records"]=entries["chunks"]
    entries["sum"]=entries["store"]=[TOPICS["kernel"]]
    result=[]
    for name in dict.fromkeys(part.strip() for part in query.split(",")):
        if name=="start":
            result.append((path.parents[1]/"SHORT.md").read_text(encoding="utf-8").rstrip("\n"))
        elif name in TOPICS:
            result.append(TOPICS[name])
        elif name in entries:
            result.extend(entries[name])
        else:
            raise Error(None,"E_SYMBOL",f"Unknown reference {name!r}.","Use rill ref for topics.")
    if "emit(item,...)->void" in result:
        result.append("item = text, integer or buf. ... repeats the preceding argument zero or more times.")
    return "\n".join(dict.fromkeys(result))+"\n"
