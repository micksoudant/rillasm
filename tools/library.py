"""Generate the compact positional reference from the compiler's ordinary intrinsics."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/rillasm/scripts"))
from primitives import OPS, SPECIAL

EXTRA={
    "read":["buf","buf,u64"], "write":["buf","buf,u64"], "digits":["u64"],
    "batch":[""], "put":["buf,u64,v64"], "fill32":["buf,u64,u64,u32,u64,u64"],
}
PARAMS={
    "count":"buf,u8","pick":"u64,int-literal,...","fastmask":"","slurp":"",
    "emit":"item,...","wide":"","option":"text-literal","lanes":"text-literal",
    "ascii64":"text-literal","inverse":"text-literal,int-literal",
    "lookup":"text-literal,u8","buffer":"u64",
}
EXTRA["lanes"]=["text-literal,int-literal"]


def render():
    if PARAMS.keys()!=SPECIAL.keys() or EXTRA.keys()-(OPS.keys()|SPECIAL.keys()):
        raise ValueError("Check special signatures")
    rows=[]
    for key in sorted(OPS.keys()|SPECIAL.keys()):
        if key in OPS:
            result,*params=OPS[key]
            primary=",".join(params)
        else:
            result,primary=SPECIAL[key],PARAMS[key]
        for args in sorted([primary,*EXTRA.get(key,[])],key=len):
            rows.append(f"{key}({args})->{result}")
    return """Positional calls. See apps.md for valid values, effects and context restrictions.
item means text, integer or buf. ... repeats the preceding argument zero or more times.
Literal parameters require compile-time literal values.

"""+"\n".join(rows)+"""

Language forms
len(text|buf|typed-array|record-array)->u64
print(number)->void
read_byte()->u32
zeros(int-literal)->Buf[T]
span(Span[R],u64,u64)->Span[R]
R()->record-value
R(u64)->Span[R]
range([start,]end[,step]) iterates u64
chunks(u64), records(u64) yield buf
sum and store are kernel forms. Numeric casts use the destination type name.
"""


if __name__=="__main__":
    sys.stdout.write(render())
