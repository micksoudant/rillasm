"""Scalar-only value layouts and typed, block-scoped record storage."""
import ast as A
from collections import namedtuple
from storage import width


class Layout(namedtuple("Layout","tag fields offsets stride name key file line export")):
    __slots__=()

    def definition(self):
        from language import CTYPE
        members = "".join(f"{CTYPE[t]} f_{k};" for k,t in self.fields.items())
        checks = [f"sizeof({self.tag})=={self.stride}"]
        checks += [f"__builtin_offsetof({self.tag},f_{k})=={o}" for k,o in self.offsets.items()]
        return f"typedef struct {{{members}}} {self.tag};\n_Static_assert({' && '.join(checks)},\"record layout\");\n"


def layout(node, module, export):
    from language import Error, TYPES, ident, name
    from primitives import RESULT
    key = ident(node,node.name)
    if (key in RESULT and key not in {"batch","utf8"}) or key in ("main","span","Span"):
        raise Error(node,"E_NAME","Use a record name distinct from built-ins.")
    if (node.bases or node.keywords or getattr(node,"type_params",None)
            or [name(d) for d in node.decorator_list] != ["record"]):
        raise Error(node,"E_RECORD","Use @record with scalar field declarations.")
    fields, offsets = {}, {}
    size, alignment = 0,1
    for field in node.body:
        if not isinstance(field,A.AnnAssign) or field.value or not field.simple:
            raise Error(field,"E_RECORD","Expected a field such as n:u64.")
        k,t = name(field.target),name(field.annotation)
        if t not in TYPES:
            raise Error(field,"E_LIFETIME","Only fixed-width scalar fields may be stored.")
        if k in fields or not k.isascii():
            raise Error(field,"E_FIELD","Use distinct ASCII field names.")
        size_bytes = width(t)
        alignment = max(alignment,size_bytes)
        offsets[k] = (size+size_bytes-1)//size_bytes*size_bytes
        fields[k] = t
        size = offsets[k]+size_bytes
    return Layout(f"rl_rec_{len(module)}_{module}_{key}",fields,offsets,
                  (size+alignment-1)//alignment*alignment,key,
                  f"{module}.{key}" if module else key,node.source_file,node.lineno,export)


class Records:
    def record_binding(self, dst, x):
        from language import Error, name, call
        if not isinstance(x,A.Call):
            return False
        key = name(x.func)
        if key in self.layouts:
            rec = self.layouts[key]
            if call(x,key,0):
                self.locals_bytes += rec.stride
                if self.locals_bytes>65536:
                    raise Error(x,"E_STACK","Local storage exceeds 64 KiB.")
                var = self.declare(dst,"Value$"+rec.tag,layout=rec)
                self.put(f"{rec.tag} {var} = {{0}};")
            elif call(x,key,1):
                count = self.expr(x.args[0],"u64")
                var = self.declare(dst,"Span$"+rec.tag,layout=rec)
                self.put(f"rl_buf {var} __attribute__((cleanup(rl_drop))) = rl_array({count},{rec.stride});")
            else:
                raise Error(x,"E_RECORD","Use Type() or Type(count).")
            return True
        if key=="span" and key not in self.funcs:
            if not call(x,"span",3):
                raise Error(x,"E_ARITY","Use span(array,start,length).")
            src,start,count=x.args
            p=self.binding(src)
            if p.kind!="Span":
                raise Error(src,"E_SPAN","Expected a record array.")
            offset,n=self.expr(start,"u64"),self.expr(count,"u64")
            var=self.declare(dst,p.type,layout=p.layout,borrow=p.roots)
            stride=p.stride
            self.put(f"rl_buf {var} = rl_span(v_{src.id},{offset},{n},{stride});")
            return True
        return False

    def member(self, x, type_only=False):
        from language import Error
        indexed = isinstance(x.value,A.Subscript)
        src = x.value.value if indexed else x.value
        p = self.binding(src)
        if p.kind!=("Span" if indexed else "Value"):
            raise Error(x,"E_FIELD","Use value.field or rows[i].field.")
        rec = p.layout
        if x.attr not in rec.fields:
            raise Error(x,"E_FIELD",f"Unknown field {x.attr!r}.","Choose "+", ".join(rec.fields))
        if type_only:
            return rec.fields[x.attr]
        base="v_"+src.id
        if indexed:
            i=self.index(x.value.slice)
            base=f"(({rec.tag}*){base}.p)[rill_priv_index({i},{base}.n/{p.stride})]"
        return f"{base}.f_{x.attr}",rec.fields[x.attr]
