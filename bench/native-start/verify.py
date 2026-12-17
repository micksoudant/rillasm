"""Independent integer oracle and parser/driver boundary probes."""
import json
import operator as op
from pathlib import Path
import random
import subprocess as sp
import tempfile

from bootstrap import bootstrap

ALL = bytes(range(256))
OPS = {"+":op.add,"-":op.sub,"*":op.mul,"/":op.floordiv,"%":op.mod,
       "&":op.and_,"|":op.or_,"^":op.xor,"<<":lambda x,y:x<<(y&7),
       ">>":lambda x,y:x>>(y&7),"==":op.eq,"!=":op.ne,"<":op.lt,
       "<=":op.le,">":op.gt,">=":op.ge}


def tree(rng,depth,symbol=None):
    if not depth:
        if rng.randrange(2):
            return "x",ALL
        n = rng.randrange(256)
        return rng.choice([bin(n),hex(n),f"{n:04d}"]),bytes([n])*256
    symbol = symbol or rng.choice([*OPS,"?"])
    if symbol=="?":
        cond,c = tree(rng,depth-1,"!=") if depth>1 else ("(x<128)",bytes(x<128 for x in ALL))
        yes,y = tree(rng,depth-1)
        no,n = tree(rng,depth-1)
        return f"({cond}?{yes}:{no})",bytes(a if flag else b for flag,a,b in zip(c,y,n))
    lhs,a = tree(rng,depth-1)
    if symbol in ("/","%"):
        n = rng.randint(1,255)
        rhs,b = f"({n})",bytes([n])*256
    else:
        rhs,b = tree(rng,depth-1)
    return f"({lhs}{symbol}{rhs})",bytes(OPS[symbol](x,y)&255 for x,y in zip(a,b))


def verify(folder,vbmi):
    compiler = folder/"native"
    bootstrap(compiler,vbmi)
    source = folder/"test.rk"
    check = [compiler,"check",source]
    rng = random.Random(924)
    cases = [tree(rng,4,symbol) for symbol in [*OPS,"?"]*4]
    cases += [("x-65&223<13?x+13:x-65&223<26?x-13:x",
               bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                               b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm")),
              ("x"+"+1"*256,ALL),("("*96+"x"+")"*96,ALL),
              ("x<4?0:x>240?255:x",bytes(0 if x<4 else 255 if x>240 else x for x in ALL))]
    executions = 0
    for i,(expr,table) in enumerate(cases):
        exe = folder/f"program{i}"
        source.write_text("\r\n\t:= "+expr+"\r\n")
        sp.run([compiler,"build",source,"-o",exe],check=True)
        for size in (0,1,63,64,65,256,65535,65536,65537):
            data = ALL if size==256 else rng.randbytes(size)
            if sp.check_output([exe],input=data)!=data.translate(table):
                raise ValueError(expr,size,vbmi)
            executions += 1
    with open("/dev/full","wb") as full:
        if sp.run([exe],input=ALL,stdout=full).returncode!=1:
            raise ValueError("write error")
    source.write_text(" main ( _1 , !y ) : u8 := _1")
    if json.loads(sp.check_output([*check,"--json"]))["abi"]["main"]!=(
            "void rill_main(const uint8_t *restrict v__1, uint8_t *restrict v_y, uint64_t count)"):
        raise ValueError("ABI")
    original = source.read_bytes()
    if sp.run([compiler,"build",source,"-o",source],capture_output=True).returncode!=1 or source.read_bytes()!=original:
        raise ValueError("overwrite")
    invalid = ["","x","main(!y,x):u8:=x","main(x,!x):u8:=x","main(x,!y):u8:=y",
               "main(x,! y):u8:=x","main(x,!y):u16:=x",":=x\n:=x",":=x\0",":=ÿ",
               ":=x"+" "*65534]
    invalid += [":="+e for e in ("","x<1<2","x?0:1","x/0","x/(2+1)","x%x","x<1?x:out",
                                 "x\n+1","1.5","256","0xfff","0b2","x +","x <<","x=0",
                                 "x"+"+1"*257,"("*97+"x"+")"*97)]
    for bad in invalid:
        source.write_text(bad)
        if sp.run(check,capture_output=True).returncode!=1:
            raise ValueError("expected rejection",bad[:100])
    return dict(vbmi=vbmi,programs=len(cases),executions=executions,invalid=len(invalid))


if __name__=="__main__":
    flags = Path("/proc/cpuinfo").read_text().split("\n\n")[0].split()
    for vbmi in (False,True):
        if vbmi and not {"avx512f","avx512bw","avx512vbmi"}.issubset(flags):
            print("skipping AVX-512 VBMI")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            print(verify(Path(tmp),vbmi))
