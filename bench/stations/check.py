"""Cross-check the two weather implementations, UTF-8 validation and record reader."""
from pathlib import Path
import json
import itertools
import random
import subprocess as sp
import tempfile
from sample import repo
from run import inputs, sha

def oracle(rows):
    by={}
    for name,val in rows:
        by.setdefault(name,[]).append(val)
    def ten(v): return ('-' if v<0 else '')+str(abs(v)//10)+'.'+str(abs(v)%10)
    def fmt(k):
        vals=by[k]
        avg=(2*sum(vals)+len(vals))//(2*len(vals))
        return f"{k}={ten(min(vals))}/{ten(avg)}/{ten(max(vals))}"
    data=''.join(f"{key};{ten(val)}\n" for key,val in rows).encode()
    return data,('{' + ', '.join(map(fmt,sorted(by,key=lambda k:k.encode('utf-16be'))))+'}\n').encode()
def cases():
    yield 'empty',[]
    yield 'odd',[(k,v) for k,v in zip('AABBCCCCDDDDEEEEFFGGHH',[10,11,-10,-11,-1,0,0,0,-1,-1,0,0,1,1,0,0,0,1,-1,0,23,24])]
    names=[chr(i)+'Z' for i in [0,1,2,127,128,255,0x7ff,0x800,0x801,0xD7FF,0xE000,0xEFFF,0xF000,0xFEFF,0xFFFF,0x10000,0x10001,0x1FFFF,0xF0000,0x10FFFF]]
    rng=random.Random(479)
    names+=['ab'+name for name in names]+['a'*n for n in range(1,101)]+['🐈'*n for n in range(1,26)]+['ÿ'*n for n in range(1,51)]
    names+=['𐀀','','퟿','x','x\0','x\0\0','💩','́','é','é','a\u2028b','a\ufeffb']
    yield 'utf8',[(n,rng.randint(-999,999)) for n in names*10]
    yield 'all_tenths',[('z',v) for v in range(-999,1000)]
    yield '10k',[(str(i),rng.randint(-999,999)) for i in range(10000)]
    yield 'maximum',[(str(i).rjust(100,'0'),-999) for i in range(10000)]
    for i in range(0,108):
        n=262144-i
        tail=n%6
        pad=[('a'*(tail+1),0)]+[('a',0)]*(n//6-1)
        yield f'cross_{i}',pad+[('🐈'*25,-999),('z',1)]

src='''def main():
 for b in records(number(arg(1))):
  emit(len(b),"\\n")
  write(b)
 return 0
'''
def reader(argv,data,cap):
  p=sp.run(argv+[str(cap)],input=data,capture_output=True,timeout=10)
  assert p.returncode==0,(p.returncode,p.stderr)
  b=p.stdout
  off=0
  i=0
  while i<len(b):
      end=b.index(b'\n',i)
      n=int(b[i:end])
      row=b[end+1:end+1+n]
      i=end+1+n
      assert n and len(row)==n and row==data[off:off+n]
      off+=n
      assert row.endswith(b'\n') or (off==len(data) and b'\n' not in row)
  assert off==len(data)
  return len(data)

validator="""def main():
    batch()
    b=slurp()
    out=buffer(len(b))
    pos=0
    i=0
    while i<len(b):
        n=u64(b[i])
        out[pos]=u8(utf8(slice(b,i+1,n)))
        pos+=1
        i+=1+n
    write(out,pos)
    return 0
"""

def corpus():
    data=bytearray()
    expected=bytearray()
    def add(x):
        data.append(len(x))
        data.extend(x)
        try: x.decode()
        except UnicodeDecodeError: expected.append(0)
        else: expected.append(1)
    for n in range(3):
        for x in itertools.product(range(256),repeat=n): add(bytes(x))
    for i in range(0x110000):
        add(chr(i).encode('utf-8','surrogatepass'))
    rng=random.Random(137)
    for _ in range(150000): add(rng.randbytes(rng.randint(3,60)))
    for i in range(0xdf,0xf6):
        for j in range(256):
            for last in [b'',b'\x80',b'\x80\x80',b'\x80\x80\x80',b'\xff',b'\x80\xff']:add(bytes([i,j])+last)
    return data,expected


def run(d):
    def build(target,label,path,source=None):
        exe=d/(target+label)
        sp.run([repo/"rill","build",path,"--target",target,"-o",exe],input=source,text=True,check=True)
        return (["qemu-aarch64-static"] if target=="aarch64" else [])+[exe]
    report={}
    apps=[]
    stream,valid=corpus()
    for target in ["x86-64","aarch64"]:
        row=report[target]=dict(oracle=0,bad=0,reader_cases=0,reader_bytes=0)
        cmd=build(target,"validator","-",validator)
        if sp.check_output(cmd,input=stream)!=valid: raise ValueError("utf8")
        row["utf8"]=len(valid)
        cmd=build(target,"reader","-",src)
        for cap in [1,2,3,7,8,9,13,16,128,255,262144]:
            for data in [b'',b'\n',b'a',b'\n'*250,b'x\nyyyyy\nZZZ',b'a'*cap,b'X'*cap+b'\n',
                         b'a'*(cap+1)+b'\nb',b'a\n'+b'b'*(cap*3+9)+b'\nc\nd',
                         b'x'*1048577+b'\nabc\ndef',random.Random(555).randbytes(1023)]:
                row["reader_bytes"]+=reader(cmd,data,cap)
                row["reader_cases"]+=1
        for folder in ["apps","examples/projects"]:
            cmd=build(target,Path(folder).name,repo/f"{folder}/weather.rill")
            apps.append((cmd,row))
            for bad in [b"Missing\nB;1.0",b"X\rY;1.0",b"\x80;1.0",b"\xc0\xbf;1.0",b"\xed\xa0\x80;1.0",
                        b"\xf4\x90\x80\x80;1.0",b"X;1.x",b";1.0",b"X;100.0",b"a"*101+b";0.0",
                        b"\n".join(f"{i};1.2".encode() for i in range(10001))]:
                for suffix in [b"",b"\n"]:
                    p=sp.run(cmd,input=bad+suffix,capture_output=True,timeout=10)
                    if p.returncode!=1 or p.stdout: raise ValueError((cmd,bad[:10]))
                    row["bad"]+=1
    inp=d/"input"
    for case,rows in cases():
        data,expected=oracle(rows)
        for terminated in [False,True]:
            raw=data if terminated else data[:-1]
            inp.write_bytes(raw)
            for cmd,row in apps:
                actual=(sp.check_output(cmd+[inp],timeout=10) if case.startswith("cross")
                        else sp.check_output(cmd,input=raw,timeout=10))
                if actual!=expected: raise ValueError((cmd,case,terminated))
                row["oracle"]+=1
    report["fixtures"]={}
    for tag,data in inputs():
        def parse_row(line):
            k,t=line.split(b';')
            return k.decode(),int(t.replace(b'.',b''))
        regenerated,expected=oracle(list(map(parse_row,data.splitlines())))
        if regenerated!=data.replace(b";-0.0\n",b";0.0\n"): raise ValueError(tag)
        report["fixtures"][tag]=dict(input=sha(data),output=sha(expected))
    return report


if __name__=="__main__":
    if not __debug__: raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(Path(tmp)),indent=2))
