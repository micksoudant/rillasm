"""Frozen interfaces and RillASM reference implementations for the ten-task study."""
from cases import BRIEF, cases
from pathlib import Path
import sys
repo=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(repo))
from agent.dense import unpack,pack

MODES=("plain","ascii","han","rust","go","old")
DENSE=("ascii","han")
OLD=(1,2,3,4,5,7,8)
ORDERS=[list(range(1,11)),[6,7,8,9,10,1,2,3,4,5],[10,5,9,4,8,3,7,2,6,1]]
NUM=(1,2,5,9)
CLI=(3,4)
def tasks(mode,block):
    return [i for i in ORDERS[block] if mode!="old" or i in OLD]

RILL_TYPES={9:"""@record
class Bin:
    sum:u64
    n:u64
""",10:"""@record
class Sample:
    value:u8
@record
class Flag:
    tag:u8
    weight:u8
"""}
RUST_TYPES={9:"#[derive(Default,Clone)] struct Bin{sum:u64,n:u64}\n",
            10:"struct Sample{value:u8}\nstruct Flag{tag:u8,weight:u8}\n"}
GO_TYPES={9:"type Bin struct{sum,n uint64}\n",10:"type Sample struct{value byte}\ntype Flag struct{tag,weight byte}\n"}
RILL_SIG={1:"def solve(b:buf)->u64",6:"def solve(b:buf)",9:"def solve(b:buf,a:Span[Bin])->u64",10:"def solve(a:Span[Sample],f:Span[Flag])"}
RUST_SIG={1:"fn solve(b:&[u8])->u64",6:"pub fn solve(b:&mut [u8])",7:"fn solve(b:&mut [u8])",9:"fn solve(b:&[u8],a:&mut [Bin])->u64",10:"fn solve(a:&mut [Sample],f:&[Flag])"}
GO_SIG={1:"func solve(b []byte) uint64",6:"func solve(b []byte)",9:"func solve(b []byte,a []Bin) uint64",10:"func solve(a []Sample,f []Flag)"}

def signature(m,i):
    if i in CLI: return ""
    if m=="go": return GO_SIG.get(i,GO_SIG[1 if i in NUM else 6])
    if m=="rust": return RUST_SIG.get(i,RUST_SIG[1 if i in NUM else 7])
    return RILL_SIG.get(i,RILL_SIG[1 if i in NUM else 6])

def types(m,i):
    return (GO_TYPES if m=="go" else RUST_TYPES if m=="rust" else RILL_TYPES).get(i,"")

def files(m,i,answer):
    if m in DENSE: answer=unpack(answer,m)
    if i in CLI:
        return {"main."+{"rust":"rs","go":"go"}.get(m,"rill"):answer}
    answer=answer.rstrip()+"\n"
    if m=="rust":
        pre="use std::io::{Read,Write};\n"+types(m,i)
        callee="view::solve" if i==6 else "solve"
        pre+="const _:fn"+signature(m,i).split("solve")[1]+"="+callee+";\n"
        start="fn main(){let mut b=Vec::new();std::io::stdin().read_to_end(&mut b).unwrap();"
        end="std::io::stdout().write_all(&b).unwrap();}\n"
        if i==6:
            return {"view.rs":answer,"main.rs":pre+"mod view;"+start+"view::solve(&mut b);"+end}
        body='println!("{}",solve(&b));}\n' if i in NUM else "solve(&mut b);"+end
        if i==9: body='let mut a=vec![Bin::default();16];println!("{}",solve(&b,&mut a));for x in a{println!("{}",x.sum);println!("{}",x.n)}}\n'
        if i==10:
            body="""let mut a:Vec<_>=b.iter().map(|&value|Sample{value}).collect();
let f:Vec<_>=(0..b.len()).map(|i|Flag{tag:(i%7)as u8,weight:(i%5+1)as u8}).collect();
solve(&mut a,&f);
b.resize(a.len()*3,0);
for i in 0..a.len(){b[3*i]=a[i].value;b[3*i+1]=f[i].tag;b[3*i+2]=f[i].weight;}
"""+end
        return {"main.rs":pre+answer+start+body}
    if m=="go":
        pre='package main\nimport("io";"os"'+(';"fmt"' if i in NUM else '')+')\n'+types(m,i)
        pre+="var _ "+signature(m,i).replace(" solve(","(")+"=solve\n"
        start="func main(){b,_:=io.ReadAll(os.Stdin);"
        end="os.Stdout.Write(b)}\n"
        if i==6: return {"view.go":answer,"main.go":pre+start+"solve(b);"+end}
        body="fmt.Println(solve(b))}\n" if i in NUM else "solve(b);"+end
        if i==9: body="a:=make([]Bin,16);fmt.Println(solve(b,a));for _,x:=range a{fmt.Println(x.sum);fmt.Println(x.n)}}\n"
        if i==10:
            body="""a:=make([]Sample,len(b));f:=make([]Flag,len(b))
for i,v:=range b{a[i].value=v;f[i]=Flag{byte(i%7),byte(i%5+1)}}
solve(a,f)
b=make([]byte,len(a)*3)
for i,v:=range a{b[3*i]=v.value;b[3*i+1]=f[i].tag;b[3*i+2]=f[i].weight}
"""+end
        return {"main.go":pre+answer+start+body}
    start="def main():\n    b=slurp()\n"
    end="    return 0\n"
    body="    result:u64=solve(b)\n    print(result)\n" if i in NUM else "    solve(b)\n    write(b)\n"
    if i==6: return {"view.rill":answer,"main.rill":"from view import solve\n"+start+body+end}
    if i==9: body="    a=Bin(16)\n    result:u64=solve(b,a)\n    print(result)\n    for i in range(16):\n        print(a[i].sum)\n        print(a[i].n)\n"
    if i==10:
        body="""    n=len(b)
    a=Sample(n)
    f=Flag(n)
    for i in range(n):
        a[i].value=b[i]
        f[i].tag=u8(i%7)
        f[i].weight=u8(i%5+1)
    solve(a,f)
    out=buffer(3*n)
    for i in range(n):
        out[3*i]=a[i].value
        out[3*i+1]=f[i].tag
        out[3*i+2]=f[i].weight
    write(out)
"""
    return {"main.rill":types(m,i)+answer+start+body+end}

# Each broken body is supplied to authors. Keep signatures and types in the packet.
BAD={
5:("p=0;n=0\n while p<len(b):\n  p+=1+u64(b[p])\n  n+=1\n return n",
   "let(mut p,mut n)=(0,0);while p<b.len(){p+=1+b[p]as usize;n+=1}n",
   "p,n:=0,uint64(0);for p<len(b){p+=1+int(b[p]);n++};return n"),
7:("for i in range(len(b)):b[i]=255-b[i]",
   "for x in b{*x=255-*x}","for i:=range b{b[i]=255-b[i]}"),
8:("for i in range(1,len(b)):b[i]=b[i]+b[0]",
   "for i in 1..b.len(){b[i]=b[i].wrapping_add(b[0])}","for i:=1;i<len(b);i++{b[i]+=b[0]}"),
9:("for x in b:a[u64(x)%16].n+=1\n return a[0].n",
   "for &x in b{a[(x%16)as usize].n+=1}a[0].n","for _,x:=range b{a[x%16].n++};return a[0].n"),
10:("for i in range(len(a)):a[i].value+=f[i].tag",
    "for i in 0..a.len(){a[i].value=a[i].value.wrapping_add(f[i].tag)}","for i:=range a{a[i].value+=f[i].tag}")}
def starter(m,i):
    if i not in BAD: return signature(m,i)
    if m in ("rust","go"): return signature(m,i)+"{"+BAD[i][1 if m=="rust" else 2]+"}"
    src=signature(m,i)+":\n "+BAD[i][0]+"\n"
    if m not in DENSE: return src.strip()
    # Compact the valid typed file first, then omit the declarations fixed by the caller.
    text=pack(types(m,i)+src,m)
    return text[text.index("def solve"):].strip()

REFERENCE={
1:"""def solve(b:buf)->u64:
 h=7
 for x in b:h=h*257+u64(x)+1
 return h
""",
2:"""def solve(b:buf)->u64:
 a=0
 for i in range(len(b)//2):
  x=u64(load16(b,2*i))
  k=i%16
  a^=((x<<k)|(x>>(16-k)))&65535
 return a
""",
3:"""def main():
 n=0
 active=0
 for b in chunks(4096):
  for x in b:
   d=x>=48 and x<=57
   if d and not active:n+=1
   active=d
 print(n)
 return 0
""",
4:"""def main():
 p:u8=0
 for b in chunks(4096):
  for i in range(len(b)):
   x=b[i]
   b[i]=x^p
   p=x
  write(b)
 return 0
""",
5:"""def solve(b:buf)->u64:
 p=0
 n=0
 while p<len(b):
  end=p+1+u64(b[p])
  if end>=len(b):break
  s:u8=0
  for i in range(p+1,end):s+=b[i]
  if b[end]==s:n+=1
  p=end+1
 return n
""",
6:"""@export
def solve(b:buf):
 for i in range(len(b)):
  x=u64(b[i])*3+2
  b[i]=255 if x>255 else u8(x)
""",
7:"""def solve(b:buf):
 for i in range(0,len(b),32):
  for j in range(16):
   k=i+31-j
   t=b[k]
   b[k]=255-b[i+j]
   b[i+j]=255-t
""",
8:"""def solve(b:buf):
 for i in range(1,len(b)):b[i]=b[i]+b[i-1]
""",
9:"""def solve(b:buf,a:Span[Bin])->u64:
 for x in b:
  j=u64(x)%16
  a[j].sum+=u64(x)
  a[j].n+=1
 r=0
 for i in range(16):r+=a[i].sum*(i+1)+a[i].n*a[i].n
 return r
""",
10:"""def solve(a:Span[Sample],f:Span[Flag]):
 for i in range(len(a)):a[i].value=(a[i].value+f[i].tag)*f[i].weight
"""}

def card(mode):
    if mode=="rust":
        return """Rust 2021 std, rustc -O. Choose explicit wrapping where needed. For 3,4 submit entire standalone program with imports. For 6 submit view.rs (public function only). Otherwise submit function only, std::io::{Read,Write} already imported. Fixed structs are provided."""
    if mode=="go":
        return """Go, go build, standard library. For 3,4 submit entire package main program with imports. For 6 submit view.go including package main. Otherwise submit function only, io and os already imported and fmt for numeric tasks. Fixed structs are provided."""
    s="""RillASM. Submit function only, except CLI tasks 3 and 4 (full main), and 6 (module exporting solve). Callers and record types supplied. Unsigned u8/u16/u64 wrap per operation. First assignment declares per block, variable types fixed. No implicit widening. Bare integers default u64, literals take context, use e.g. p:u8=0. buf is mutable bytes. len(b) is u64, b[i] is u8 with u64 index. load16(b,i) unaligned little endian u16. Use + - * // % ^ & | << >>, comparisons, and or not, break, continue, compound updates on scalars. No chained comparisons. Declare once outside loops for carried state. print(n) writes decimal and LF. write(b) writes entire raw buffer. chunks(4096) iterates stdin buffers until EOF. Iterate named buf for u8. No comments."""
    if mode!="old":
        s+=" Record spans support a[i].field and compound updates. Use the fixed types as given."
    if mode not in DENSE:
        return s+"""
Python-like indentation. Cast u8(x),u16(x),u64(x). Use if x: with else:, while condition:, for i in range(start,end,step): exclusive end, or range(end). Put @export on its own line above solve for task 6.
def main():
 n=0
 for b in chunks(4096):
  for x in b:n+=u64(x)
 print(n)
 return 0"""
    each,cond,other,loop,ret,u=("@","?",":","!","=","U") if mode=="ascii" else ("每","如","别","当","回","无")
    return s+f"""
Braces. Semicolons separate statements, optional after }}. Cast u8(x),u16(x),{u}(x) for u64. Use {cond}x{{...}}{other}{{...}}, {loop}condition{{...}}, {each}i start,end,step{{...}} exclusive end or {each}i end{{...}}. Function def solve(b:buf)->u64{{{ret}len(b)}}. Use @export;def solve(b:buf){{...}} for task 6. Bare block is main.
{{n=0;{each}b:chunks(4096){{{each}x:b{{n+={u}(x)}}}}print(n);{ret}0}}"""

def packet(mode,block):
    p=["""Solve all numbered tasks independently in the listed order. Minimize model tokens with correct, fast, safe code. Use only the given language and standard library. Normal binary stdin/stdout, exit 0. No external files, unsafe operations or hardcoding. Indices start at zero. Non-CLI tasks receive the whole input with a fixed caller. Do not write output yourself in these tasks. For 6,7,8 mutate b in place. Keep all function signatures and use supplied records. Use flag fields as supplied rather than recomputing them. Do not redeclare types. Broken functions are edits. Submit the full replacement each time.
Use ./submit with stdin containing lines @@N then your complete source for task N, followed by @@M etc. No Markdown. Send all initial answers together. A submission compiles and runs three small examples. Repair failures by resubmitting only changed tasks. Up to eight submissions per task. Last submission scored against held-out tests. No other commands or feedback. Only public checks appear here.""",card(mode)]
    for i in tasks(mode,block):
        prefix=types(mode,i)
        if mode in DENSE and prefix: prefix=pack(prefix,mode)
        text=f"@@{i} {BRIEF[i]}"
        demo,want=next(cases(i,"public"))
        text+=f"\nExample raw input {demo!r} gives stdout {want!r}."
        if prefix: text+="\nProvided types\n"+prefix.rstrip()
        if i not in CLI: text+="\n"+starter(mode,i)
        p.append(text)
    return "\n\n".join(p)+"\n"
