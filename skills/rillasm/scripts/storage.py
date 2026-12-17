"""Checked storage shared by the ABI, call checker and native emitters."""
from collections import namedtuple


def width(t):
    return int(t[1:]) // 8


class Slot(namedtuple("Slot","name type kind element stride extent access origin scope roots layout")):
    """A lexical binding. Extents are in elements. Roots are possible owners within a function."""
    __slots__=()

    @property
    def array(self):
        return self.kind in ("In","Out","Buf")

    def length(self):
        if self.extent=="shared": return "count"
        if self.extent=="bytes": return f"(v_{self.name}).n"
        if self.extent=="records": return f"(v_{self.name}.n/{self.stride})"
        if isinstance(self.extent,int): return f"{self.extent}ULL"
        raise ValueError("No stored extent")

    def parameter(self,kernel):
        from language import CTYPE
        if self.kind=="Span": return f"rl_buf v_{self.name}"
        const="const " if self.kind=="In" else ""
        ptr=("*restrict " if kernel else "*") if self.array else ""
        return f"{const}{CTYPE[self.type if not self.array else self.element]} {ptr}v_{self.name}"


def slot(k,t,scope,*,layout=None,size=None,borrow=None,iteration=False):
    """Scope zero is the caller. A view keeps its source roots but has its own length."""
    if ":" in t:
        kind,element=t.split(":")
        stride=width(element)
        extent="shared" if scope==0 else size
        access={"In":"r","Out":"w","Buf":"rw"}[kind]
    elif layout:
        kind=t.partition("$")[0]
        element,stride,access=layout.tag,layout.stride,"rw"
        extent="records" if kind=="Span" else None
    elif t=="buf":
        kind,element,stride,extent,access="buf","u8",1,"bytes","rw"
    else:
        return Slot(k,t,"value",t,None,None,None,"value",scope,frozenset(),None)
    if borrow is not None:
        origin,roots="view",borrow
    elif scope==0:
        # External callers guarantee disjoint Out, including on forwarding calls.
        # Inputs can overlap. Make no disjointness inference for spans or bytes.
        origin="caller"
        roots=frozenset([(0,k if kind=="Out" else None)])
    else:
        origin="iteration" if iteration else "owner"
        roots=frozenset([(scope,k)])
    return Slot(k,t,kind,element,stride,extent,access,origin,scope,roots,layout)


def array_argument(node,actual,formal,seen):
    from language import Error
    if not actual.array or actual.element!=formal.element or formal.access not in actual.access:
        raise Error(node,"E_BUFFER",f"Expected {formal.type}, found {actual.type}.")
    for root in actual.roots:
        if root in seen and (seen[root] or "w" in formal.access):
            raise Error(node,"E_ALIAS","An output cannot overlap another argument.")
        seen[root]="w" in formal.access
