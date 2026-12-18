"""Generate 256 independent stream entries, then check every byte/reference pair."""
from pathlib import Path
import json
import subprocess as sp
import tempfile

RILL=Path(__file__).resolve().parents[2]/"rill"
SOURCE = """
#include <stdint.h>
#include <stdio.h>
DECL
int main(void){
    uint8_t bytes[131092];
    for(unsigned i=0;i<sizeof bytes;i++)bytes[i]=(73*i+3)&255;
    uint64_t (*call[])(const uint8_t*,uint64_t)={LIST};
    unsigned lengths[]={0,1,7,15,16,17,31,32,33,255,256,257,65535,65536,65537,131091};
    for(int k=0;k<=255;k++){
        for(int x=0;x<=255;x++){
            uint8_t block[32];
            for(int i=0;i<32;i++)block[i]=x;
            unsigned delta=x>=k?x-k:k-x;
            for(int n=1;n<32;n++)if(call[k](block,n)!=n*delta)return 1;
        }
        for(unsigned j=0;j<sizeof lengths/sizeof lengths[0];j++){
            unsigned n=lengths[j];
            uint64_t expected=0;
            for(unsigned i=1;i<=n;i++){
                int d=(int)bytes[i]-k;
                expected+=d<0?-d:d;
            }
            if(call[k](bytes+1,n)!=expected)return 2;
        }
    }
    puts("65536 byte/reference pairs x lengths 1..31 and 4096 unaligned buffers passed");
}
"""
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    jobs=[]
    for k in range(256):
        (p/f"{k}.rk").write_text(f"u64=x>{k}?x-{k}:{k}-x")
        jobs.append(["asm",f"{k}.rk","--backend","direct","-o",f"{k}.s"])
    sp.run([RILL,"batch"],cwd=d,input="".join(json.dumps(j)+"\n" for j in jobs),
           text=True,check=True,stdout=sp.DEVNULL)
    names=[f"fn{i}" for i in range(256)]
    decl="".join(f"uint64_t {name}(const uint8_t*,uint64_t);\n" for name in names)
    (p/"check.c").write_text(SOURCE.replace("DECL",decl).replace("LIST",",".join(names)))
    with (p/"all.s").open("w") as out:
        for i,name in enumerate(names):
            # Each standalone listing defines the same exported and local symbols.
            code=(p/f"{i}.s").read_text().split(".section .note.GNU-stack")[0]
            out.write(code.replace("rill_main",name).replace(".Lsum_",f".L{i}_"))
        out.write('.section .note.GNU-stack,"",@progbits\n')
    sp.run(["gcc","-O2","check.c","all.s","-o","check"],cwd=d,check=True)
    sp.run(["./check"],cwd=d,check=True,timeout=10)
