"""Measure standalone and repeated calls against the last GCC-only control."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys
import tempfile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEMO=ROOT/"demos/energy.rk"
BASE="8b00b076d0808e20e579476e3b714f755b3a3c71"
sys.path.insert(0,str(ROOT/"bench/peers"))
from compare import digest, stats


def variants(asm):
    # Compare zero extension methods, unrolling, and scalar tails on the
    # same block structure. This probe adapts only the direct loop body.
    unpack=asm.replace("    pcmpeqw xmm7, xmm7\n    psrlw xmm7, 8\n","")
    unpack=unpack.replace("pand xmm0, xmm7\n    psrlw xmm1, 8",
                          "punpcklbw xmm0, xmm4\n    punpckhbw xmm1, xmm4")
    yield "unpack",unpack
    yield "late_zero",asm.replace("    test rsi, rsi\n    jz .Lsq_done\n","").replace(
        "    jz .Lsq_done\n.Lsq_tiny:",".Lsq_tiny:\n    test edx, edx\n    jz .Lsq_done")
    pair=asm.replace("    pxor xmm5, xmm5\n    pxor xmm6, xmm6\n","")
    pair=pair.replace("    paddd xmm2, xmm5\n    paddd xmm3, xmm6\n","")
    pair=pair.replace("paddd xmm5,","paddd xmm2,").replace("paddd xmm6,","paddd xmm3,")
    yield "pair",pair
    start,rest=pair.split(".Lsq_loop:\n")
    vector=rest.split("    movdqu xmm0, [rdi+16]")[0]
    _,end=rest.split("    add rdi, 32\n")
    once=start+".Lsq_loop:\n"+vector+"    add rdi, 16\n"+end
    once=once.replace("edx, 32","edx, 16")
    yield "once",once[:once.index("    test dl, 16")]+once[once.index(".Lsq_eight:"):]
    start,rest=asm.split(".Lsq_loop:\n")
    body,end=rest.split("    add rdi, 32\n")
    quad=start+".Lsq_loop:\n"+body+body.replace("[rdi]","[rdi+32]").replace("[rdi+16]","[rdi+48]")
    quad=(quad+"    add rdi, 64\n"+end).replace("edx, 32","edx, 64")
    yield "quad",quad.replace("    test dl, 16","    test dl, 32\n    jz .Lsq_half\n"+
                             body+"    add rdi, 32\n.Lsq_half:\n    test dl, 16")
    compact=asm[:asm.index("    movzx ecx, byte ptr [rdi+0]")]+""".Lsq_byte:
    movzx ecx, byte ptr [rdi]
    imul ecx, ecx
    add rax, rcx
    inc rdi
    dec edx
    jnz .Lsq_byte
"""+asm[asm.index(".Lsq_done:"):]
    yield "compact",compact
    tail=compact[:compact.index(".Lsq_eight:\n")]+".Lsq_eight:\n"+compact[compact.index(".Lsq_fold:\n"):]
    yield "scalar_tail",tail.replace("and edx, 3","and edx, 15")


def loops(d,baseline,direct):
    original=sp.check_output([baseline,"asm",DEMO],text=True)
    revised=sp.check_output([direct,"asm",DEMO,"--backend","direct"],text=True)
    if original!=sp.check_output([direct,"asm",DEMO,"--backend","gcc"],text=True):
        raise ValueError("GCC control changed")
    for driver in (direct, ROOT/"rill"):
        if revised!=sp.check_output([driver,"asm",DEMO],text=True):
            raise ValueError("direct emitter changed")
    arms=dict(baseline=original,direct=revised,**dict(variants(revised)))
    sizes={}
    objects=[]
    for name,asm in arms.items():
        obj=d/(name+".o")
        sp.run(["as","--64","-o",obj,"-"],input=asm.replace("rill_main",name),text=True,check=True)
        sizes[name]=int(sp.check_output(["size",obj]).splitlines()[1].split()[0])
        objects.append(obj)
    names=", ".join(arms)
    (d/"variants.h").write_text(f"extern energy {names};\nstatic energy *const variants[] = {{{names}}};\n")
    sp.run(["gcc","-O2","-I",d,HERE/"caller.c",*objects,"-o",d/"run"],check=True)
    rows={}
    for line in sp.check_output([d/"run"],text=True).splitlines():
        n,j,reps,ns=map(int,line.split())
        rows.setdefault(n,{}).setdefault(list(arms)[j],[]).append(ns/reps)
    return dict(text_bytes=sizes,assembly={k:digest(v.encode()) for k,v in arms.items()},
                ns_per_call={n:{k:stats(v) for k,v in r.items()} for n,r in rows.items()})


def compilers(d):
    archive=sp.check_output(["git","archive",BASE,"rill","compiler"],cwd=ROOT)
    for subdir in ("baseline","direct"):
        (d/subdir).mkdir()
        sp.run(["tar","-xf","-","-C",d/subdir],input=archive,check=True)
    shutil.copyfile(ROOT/"compiler/sum_x86.py",d/"direct/compiler/sum_x86.py")
    return {k:d/k/"rill" for k in ("baseline","direct")}


def measure(d):
    drivers=compilers(d)
    info=dict(baseline=BASE,cpu=next(s.split(":",1)[1].strip()
        for s in Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),
        affinity=sorted(os.sched_getaffinity(0)),python=platform.python_version(),
        gcc=sp.check_output(["gcc","-dumpfullversion"],text=True).strip(),
        ld=sp.check_output(["ld","--version"],text=True).splitlines()[0])
    info["sources"]={p.name:digest(p.read_bytes()) for p in
        [DEMO,HERE/"caller.c",HERE/"measure.py",d/"direct/compiler/sum_x86.py"]}
    info.update(loops(d,**drivers))
    return info


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(measure(Path(tmp).resolve()),indent=2))
