"""Frozen CLI tasks. Oracle, fixtures and reference implementations are never author feedback."""
import functools
import itertools
import random

BRIEFS=[
    "New. Print longest run of consecutive bytes >=128, or 0.",
    "Edit previous. Now 255 separates records. Print that length per record, excluding delimiters. Include empty records. Process a nonempty unterminated tail. Empty input has zero records.",
    "New. Count adjacent strict increases among successive little-endian unsigned 16-bit words. Ignore odd tail. Print count.",
    "New. Replace each byte by the maximum since the last zero, inclusive of current. Zero resets and outputs zero. Write raw bytes.",
]
RULES="Small fast single-file CLI, standard library only. Binary stdin up to 8 MiB. Stdout only. Print means decimal plus LF. Three tries per task. Failed builds keep source. Invalid patches keep previous source.\n"


def line(n):
    return str(n).encode()+b"\n"


def run(data):
    return max((len(list(g)) for high,g in itertools.groupby(data,lambda x:x>=128) if high),default=0)


def expected(i,data):
    if i==1:
        return line(run(data))
    if i==2:
        parts=data.split(b"\xff")
        return b"".join(line(run(s)) for s in (parts if parts[-1] else parts[:-1]))
    if i==3:
        words=[int.from_bytes(data[j:j+2],"little") for j in range(0,len(data)-1,2)]
        return line(sum(a<b for a,b in zip(words,words[1:])))
    if i==4:
        return b"\0".join(bytes(itertools.accumulate(p,max)) for p in data.split(b"\0"))
    raise ValueError(i)


@functools.lru_cache(None)
def cases(i,group):
    r=random.Random(13418+i)
    if group=="public":
        ds=[b"",bytes([128,131,127,255,255,129,130]),bytes([5,2,0,1,7,0,6,0])]
    elif group=="hidden":
        ds=[b"\xff",b"\xff\xff",b"\0",b"\x80",b"\x80\x80",b"\x7f"*11,
            bytes([255,0,254,1,0,2,0,2,0]),bytes(range(256))*2,
            bytes([1,0,2,0,3,0,255,255,0,0,1,0,1,0,255]),
            b"\xfe"*65537+b"\xff\0\x80",b"\0"*4095+bytes([129,130,131,132,0])]
        ds+=[r.randbytes(n) for n in (3,7,16,31,64,127,257,4097,65535,65536,65537)]
        # Exact limit. All bytes high, no delimiter or reset, all words equal.
        block=b"\x80"*(8*1024*1024)
        limit=line(len(block)) if i in (1,2) else line(0) if i==3 else block
        return [(x,expected(i,x)) for x in ds]+[(block,limit)]
    elif group=="speed":
        ds=[r.randbytes(2**21-1)]
    else:
        raise ValueError(group)
    return [(x,expected(i,x)) for x in ds]


def reference(mode,i):
    if mode=="rust":
        body=[
            'let(mut n,mut m)=(0,0);for x in b{if x>=128{n+=1}else{n=0}m=m.max(n)}println!("{m}");',
            'for p in b.split_inclusive(|&x|x==255){let(mut n,mut m)=(0,0);for &x in p{if x>=128&&x<255{n+=1}else{n=0}m=m.max(n)}println!("{m}");}',
            'let v:Vec<_>=b.chunks_exact(2).map(|p|u16::from_le_bytes([p[0],p[1]])).collect();println!("{}",v.windows(2).filter(|p|p[0]<p[1]).count());',
            'let mut m=0;for x in &mut b{if *x==0{m=0}m=m.max(*x);*x=m}std::io::stdout().write_all(&b).unwrap();'
        ][i-1]
        return 'use std::io::{Read,Write};fn main(){let mut b=vec![];std::io::stdin().read_to_end(&mut b).unwrap();'+body+'}\n'
    if mode=="go":
        body=[
            'n,m:=0,0;for _,x:=range b{if x>=128{n++}else{n=0};m=max(m,n)};fmt.Println(m)',
            'n,m:=0,0;for _,x:=range b{if x==255{fmt.Println(m);n,m=0,0;continue};if x>=128{n++}else{n=0};m=max(m,n)};if len(b)>0&&b[len(b)-1]!=255{fmt.Println(m)}',
            'n:=0;var p uint16;for i:=0;i+1<len(b);i+=2{x:=uint16(b[i])+uint16(b[i+1])<<8;if i>0&&x>p{n++};p=x};fmt.Println(n)',
            'var m byte;for i,x:=range b{if x==0{m=0};m=max(m,x);b[i]=m};os.Stdout.Write(b)'
        ][i-1]
        return 'package main\nimport("io";"os"'+(';"fmt"' if i!=4 else '')+')\nfunc main(){b,_:=io.ReadAll(os.Stdin);'+body+'}\n'
    return "def main():\n b=slurp()\n"+[""" n=0
 m=0
 for x in b:
  if x>=128:n+=1
  else:n=0
  if n>m:m=n
 print(m)
""",""" n=0
 m=0
 tail=0
 for x in b:
  if x==255:
   print(m)
   m=0
   n=0
   tail=0
   continue
  tail=1
  if x>=128:n+=1
  else:n=0
  if n>m:m=n
 if tail:print(m)
""",""" n=0
 p:u16=0
 for i in range(0,len(b)//2):
  x=load16(b,i*2)
  if i>0 and x>p:n+=1
  p=x
 print(n)
""",""" m:u8=0
 for i in range(len(b)):
  if b[i]==0:m=0
  if b[i]>m:m=b[i]
  b[i]=m
 write(b)
"""][i-1]+" return 0\n"


def mutant(i):
    old,new=[(">=128",">128"),("if tail:", "if 1:"),("x>p","x>=p"),("==0","==1")][i-1]
    src=reference("short",i)
    assert src.count(old)==1
    return src.replace(old,new)
