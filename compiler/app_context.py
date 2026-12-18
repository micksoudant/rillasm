"""Read-only application index. The parser supplies declaration and expression boundaries."""
import json
import re

import app
from core import Error


def parts(words, start, end):
    """Declarators separated by top-level commas, after grammar validation."""
    depth = 0
    for i in range(start,end):
        t = words[i]
        if t=="," and depth==0:
            yield start,i
            start = i+1
        depth += (t in ("(","[","{")) - (t in (")","]","}"))
    yield start,end


class Index(app.Parser):
    def __init__(self,path,text,types,symbols):
        text = text.replace("\r\n","\n").replace("\r","\n")
        super().__init__(path,text,types,symbols)
        self.text = text
        self.lines = [0]+[m.end() for m in re.finditer("\n",text)]
        self.words = [t for t,_,_ in self.tokens]
        self.starts = []
        self.uses = {}
        self.globals = {}
        self.omit = {}

    def fail(self,message,at=None,hint=""):
        # A syntax error may quote the offending literal.
        if len(message)>128:
            message = "Invalid application syntax (long token omitted)."
        super().fail(message,at,hint)

    def mark(self):
        if not self.scopes:
            self.starts.append(self.i)
        return ""

    def reference(self,name,at):
        if not any(name in scope for scope in self.scopes):
            self.uses[at] = name
        return super().reference(name,at)

    def declare(self,name,at,dims=(),function=False):
        if not function:
            self.globals[at] = self.i
        super().declare(name,at,dims,function)

    def typ(self):
        self.uses[self.i] = self.peek()
        return super().typ()

    def offset(self,i):
        _,line,col = self.tokens[i]
        return self.lines[line-1]+col-1

    def init(self):
        start = self.i
        result = super().init()
        if self.words[start]=="{" and self.offset(self.i-1)-self.offset(start)>512:
            self.omit[start] = self.i
        return result

    def source(self,a,b):
        start = cursor = self.offset(a)
        end = self.offset(b-1)+len(self.words[b-1])
        pieces = []
        i = a
        while i<b:
            if i in self.omit or self.words[i].startswith('"') and len(self.words[i])>128:
                pos = self.offset(i)
                pieces.append(self.text[cursor:pos])
                i = self.omit.get(i,i+1)
                cursor = self.offset(i-1)+len(self.words[i-1])
                pieces.append(f"/* {cursor-pos} chars omitted */")
            else:
                i += 1
        pieces.append(self.text[cursor:end])
        if sum(map(len,pieces))>16384:
            return f"/* {end-start} chars omitted */"
        return "".join(pieces)

    def refs(self,a,b):
        return {name for i in range(a,b) if (name:=self.uses.get(i)) and
                name not in app.TYPES}

    def entries(self):
        self.unit([],[],[])
        self.starts.append(self.i)
        w = self.words
        for a,b in zip(self.starts,self.starts[1:]):
            kind = w[a]
            if kind in ("rec","type","enum"):
                names = [a+1] if kind!="enum" else [i for i,_ in parts(w,a+2,b-1)]
                source,refs = self.source(a,b),self.refs(a,b)
                for i in names:
                    sig = "enum "+w[i] if kind=="enum" and len(source)>256 else source
                    yield self.entry(i,kind,sig,source,refs,start=a)
            elif kind not in ("pub","host","callback") and w[a+1]!="(":
                first = a+1
                while w[first]=="*":
                    first += 1
                prefix = kind+"*"*(first-a-1)+" "
                for i,j in parts(w,first,b-1):
                    k = self.globals[i]
                    sig = prefix+self.source(i,k)
                    if j>k and j-k<=4 and not w[k+1].startswith('"') and len(self.source(k,j))<=48:
                        sig += self.source(k,j)
                        k = j
                    yield self.entry(i,"global",sig+";",prefix+self.source(i,j)+";",
                                     {kind}|self.refs(i,j),{kind}|self.refs(i,k))
            else:
                i = a + (kind in ("pub","host","callback"))
                end = w.index(")",i+2,b)
                stop = next(j for j in range(end+1,b) if w[j] in ("=","*=","{",";"))
                sig = self.source(a,stop+(w[stop]==";"))+("*" if w[stop]=="*=" else "")
                yield self.entry(i,kind if kind in ("host","callback") else "function",
                                 sig,self.source(a,b),self.refs(a,b),self.refs(a,stop),a)

    def entry(self,i,kind,sig,source,refs,signature_refs=None,start=None):
        row = dict(name=self.words[i],file=self.path,line=self.tokens[i if start is None else start][1],
                   kind=kind,signature=sig)
        return row,source,refs,refs if signature_refs is None else signature_refs


def kernel_entries(path,fn):
    for name in ([fn.symbol] if fn.output else [fn.symbol,"one_"+fn.name]):
        array = name==fn.symbol
        args = [fn.width+("* " if array and p.role!="scalar" else " ")+p.name for p in fn.params]
        if array:
            args.append("u64 count")
        sig = name+"("+",".join(args)+")"+("" if fn.output else ":"+fn.lane.width)
        yield dict(name=name,file=path,line=fn.line,kind="kernel",signature=sig),sig,set(),set()


def compact(source):
    """Hide comments and indentation, preserving source line numbers and quoted text."""
    text = "".join(m[0] for m in app.TOKEN.finditer(source) if not m[0].startswith("//"))
    return "\n".join(line.strip(" \t") for line in text.split("\n"))


def query(units,kernels,name,as_json):
    index,types = {},app.TYPES.copy()

    def add(entries):
        for entry in entries:
            row = entry[0]
            key = row["name"]
            if key in index:
                exc = Error("E_DUP",f"Duplicate symbol {key!r}.",row["line"])
                exc.file = row["file"]
                raise exc
            index[key] = entry

    for kernel in kernels:
        path,fn = ("<kernel>",kernel) if hasattr(kernel,"symbol") else kernel
        add(kernel_entries(path,fn))
    symbols = app.Symbols()
    for path,text in units:
        add(Index(path,text,types,symbols).entries())

    symbols.finish()
    lines = []
    if name is None:
        rows = [entry[0] for entry in index.values()]
        reply = dict(ok=True,symbols=rows)
    else:
        targets = []
        names = dict.fromkeys([name] if isinstance(name,str) else name)
        refs = set()
        for key in names:
            if key not in index:
                raise Error("E_SYMBOL",f"Unknown symbol {key!r}.")
            row,source,uses,_ = index[key]
            targets.append(dict(row,source=source))
            if not as_json:
                lines.extend([f"// {row['file']}:{row['line']}",compact(source)])
            refs.update(uses)
        # Follow types and constants in signatures without walking into function bodies.
        pending = list(refs)
        while pending:
            key = pending.pop()
            if key in index:
                for dep in index[key][3]:
                    if dep not in refs and dep in index:
                        refs.add(dep)
                        pending.append(dep)
        rows = [v[0] for k,v in index.items() if k in refs and k not in names]
        reply = dict(ok=True,targets=targets,dependencies=rows)
    if as_json:
        return json.dumps(reply,separators=(",",":"))+"\n"
    last = group = None
    seen = set()
    for row in rows:
        path = row["file"]
        if path!=last:
            lines.append("// "+path)
            last = path
        line = f"{row['line']} {row['signature']}"
        if (path,line) in seen:
            continue
        seen.add((path,line))
        prefix,_,decl = row["signature"].partition(" ")
        key = (path,row["line"],prefix) if row["kind"]=="global" else None
        if key and key==group:
            lines[-1] = lines[-1][:-1]+","+decl
        else:
            lines.append(line)
        group = key
    return "\n".join(lines)+"\n"
