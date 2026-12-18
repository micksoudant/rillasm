"""Read-only application index. The parser supplies declaration and expression boundaries."""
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
                # Don't turn a division next to the marker into a // comment.
                if self.text[pos-1:pos]=="/":
                    pieces.append(" ")
                pieces.append(f"/* {cursor-pos} chars omitted */")
                if self.text[cursor:cursor+1]=="/":
                    pieces.append(" ")
            else:
                i += 1
        pieces.append(self.text[cursor:end])
        if sum(map(len,pieces))>16384:
            return f"/* {end-start} chars omitted */"
        return "".join(pieces)

    def refs(self,a,b):
        return {name for i in range(a,b) if (name:=self.uses.get(i)) and
                name not in app.TYPES}

    def enum_entries(self,a,b):
        source = self.source(a,b)
        project = len(source)>256 or source.startswith("/*")
        w = self.words
        anchor = None
        for n,(i,j) in enumerate(parts(w,a+2,b-1)):
            sig = source
            if j>i+1:
                # A new explicit value breaks the dependency on earlier members.
                anchor = w[i],n
                refs = self.refs(i,j)
                if project:
                    value = self.source(i+2,j)
                    sig = f"enum{{{w[i]}={value}}}"
            else:
                refs = {anchor[0]} if anchor else set()
                if project:
                    value = f"{anchor[0]}+{n-anchor[1]}" if anchor else str(n)
                    sig = f"enum{{{w[i]}={value}}}"
            yield self.entry(i,"enum",sig,source,refs,start=a)

    def entries(self,targets):
        self.unit([],[],[])
        self.starts.append(self.i)
        w = self.words
        for a,b in zip(self.starts,self.starts[1:]):
            kind = w[a]
            if kind=="enum":
                yield from self.enum_entries(a,b)
            elif kind in ("rec","type"):
                source = self.source(a,b)
                yield self.entry(a+1,kind,source,source,self.refs(a,b),start=a)
            elif kind not in ("pub","host","callback") and w[a+1]!="(":
                first = a+1
                while w[first]=="*":
                    first += 1
                prefix = kind+"*"*(first-a-1)+" "
                for i,j in parts(w,first,b-1):
                    k = self.globals[i]
                    decl = self.source(i,k)
                    sig = prefix+(w[i]+" " if decl.startswith("/*") else "")+decl
                    if j>k and j-k<=4 and not w[k+1].startswith('"'):
                        init = self.source(k,j)
                        if len(init)<=48 and not init.startswith("/*"):
                            sig += init
                            k = j
                    refs = {kind}|self.refs(i,k)
                    source = uses = None
                    if w[i] in targets:
                        fragment = self.source(i,j)
                        source = sig+" "+fragment if fragment.startswith("/*") else prefix+fragment+";"
                        uses = refs | self.refs(k,j)
                    yield self.entry(i,"global",sig+";",source,uses,refs)
            else:
                i = a + (kind in ("pub","host","callback"))
                end = w.index(")",i+2,b)
                stop = next(j for j in range(end+1,b) if w[j] in ("=","*=","{",";"))
                sig = self.source(a,stop+(w[stop]==";"))+("*" if w[stop]=="*=" else "")
                refs = self.refs(a,stop)
                source = uses = None
                if w[i] in targets:
                    source = self.source(a,b)
                    uses = refs | self.refs(stop,b)
                yield self.entry(i,kind if kind in ("host","callback") else "function",
                                 sig,source,uses,refs,a)

    def entry(self,i,kind,sig,source,refs,signature_refs=None,start=None):
        if sig.startswith("/*"):
            sig = self.words[i]+" "+sig
        row = dict(name=self.words[i],file=self.path,line=self.tokens[i if start is None else start][1],
                   kind=kind,signature=sig)
        return row,source,refs,refs if signature_refs is None else signature_refs


def kernel_entries(path,fn):
    for name in ([fn.symbol] if fn.output else [fn.symbol,"one_"+fn.name]):
        array = name==fn.symbol
        args = [fn.width+("* " if array and p.role!="scalar" else " ")+p.name for p in fn.params]
        if array:
            count = "count"
            params = {p.name for p in fn.params}
            while count in params:
                count += "_"
            args.append("u64 "+count)
        sig = name+"("+",".join(args)+")"+("" if fn.output else ":"+fn.lane.width)
        yield dict(name=name,file=path,line=fn.line,kind="kernel",signature=sig),sig,set(),set()


def compact(source):
    """Hide comments and indentation, preserving source line numbers and quoted text."""
    text = "".join(m[0] for m in app.TOKEN.finditer(source) if not m[0].startswith("//"))
    return "\n".join(line.strip(" \t") for line in text.split("\n"))


def query(units,kernels,name,as_json):
    index,types = {},app.TYPES.copy()
    names = dict.fromkeys([name] if isinstance(name,str) else name or ())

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
        add(Index(path,text,types,symbols).entries(names))

    symbols.finish()
    lines = []
    shown_enums = set()
    if name is None:
        rows = [entry[0] for entry in index.values()]
        reply = dict(ok=True,symbols=rows)
    else:
        targets = []
        refs = set()
        for key in names:
            if key not in index:
                raise Error("E_SYMBOL",f"Unknown symbol {key!r}.")
            row,source,uses,_ = index[key]
            targets.append(dict(row,source=source))
            refs.update(uses)
            if not as_json:
                if source.startswith("/*"):
                    signature = row["signature"]
                    source = signature if signature.endswith(source) else signature+" "+source
                elif row["kind"]=="enum":
                    group = row["file"],row["line"],source
                    if group in shown_enums:
                        continue
                    shown_enums.add(group)
                lines.extend([f"// {row['file']}:{row['line']}",compact(source)])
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
        import json
        return json.dumps(reply,separators=(",",":"))+"\n"
    last = group = None
    seen = set()
    for row in rows:
        path = row["file"]
        if row["kind"]=="enum" and (path,row["line"],index[row["name"]][1]) in shown_enums:
            continue
        if path!=last:
            lines.append("// "+path)
            last = path
        signature = row["signature"]
        if "//" in signature or "\n" in signature:
            signature = compact(signature)
        line = f"{row['line']} {signature}"
        if (path,line) in seen:
            continue
        seen.add((path,line))
        prefix,_,decl = signature.partition(" ")
        key = (path,row["line"],prefix) if row["kind"]=="global" else None
        if key and key==group:
            lines[-1] = lines[-1][:-1]+","+decl
        else:
            lines.append(line)
        group = key
    return "\n".join(lines)+"\n"
