"""Measure experimental assembly variants against the candidate. No compiler edits."""
from pathlib import Path
import subprocess as sp
import tempfile
import json

root=Path(__file__).resolve().parents[2]
base=sp.check_output([root/"rill","asm","-","--target","x86-64"],
                     text=True,input="u64=x>37?x-37:37-x")
single="""    cmp rsi, 1
    jne .Lmany
    movzx eax, byte ptr [rdi]
    sub eax, 37
    cdq
    xor eax, edx
    sub eax, edx
    ret
.Lmany:
"""
small="""    cmp rsi, 16
    jae .Lmany
    xor eax, eax
    xor ecx, ecx
    test rsi, rsi
    jnz .Lsum_tail
    ret
.Lmany:
"""
wide="""    mov r10, rsi
    and r10, -64
    jz .Lsum_loop
    .p2align 4
.Lwide:
""" + "".join(f"""    movdqu xmm{i+3}, [rdi + rcx + {16*i}]
    psadbw xmm{i+3}, xmm2
    paddq xmm1, xmm{i+3}
""" for i in range(4))+"""    add rcx, 64
    cmp rcx, r10
    jb .Lwide
    cmp rcx, r8
    je .Lsum_reduce
"""
results={}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/"before.s").write_text(base.replace("rill_main","before"))
    for name,prefix,body in (("single",single,""),("short",small,""),("wide","",wide)):
        code=base.replace("rill_main:\n","after:\n"+prefix).replace("rill_main","after")
        code=code.replace("    .p2align 4\n.Lsum_loop:",body+"    .p2align 4\n.Lsum_loop:")
        (p/"after.s").write_text(code)
        sp.run(["gcc","-O2",root/"bench/alpha10/kernel.c","before.s","after.s","-o","run"],
               cwd=d,check=True)
        results[name]=sp.check_output(["./run"],cwd=d,text=True).splitlines()
print(json.dumps(results,indent=1))
