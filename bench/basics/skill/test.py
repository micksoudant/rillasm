"""One-shot mixed skill check. This task is separate from the paired u32 pilot."""
from pathlib import Path
import json
import random
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"bench/syntax")]
from agent.kernel import compile_source,parse,build,Error
from kernels import digest
from analyze import counts

PROMPT="Read only work/teaching/mixed/{}/card. Follow it. Its ./put is authorized for this local test. No other access or delegation."
SKILL=(ROOT/"skills/rill-k/SKILL.md").read_text()
BRIEF="""
Write four kernels, one line each in order. Preserve the listed names and argument order.
tax, grouped u32. Inputs y then x. Sum y minus five times x.
remap, u8. Scalar low, array pixels, output dest, scalar high. Clamp pixels into [low,high], assuming low<=high.
mass, f64. Array samples, scalar factor. Sum samples times factor.
stamp, u64. Scalar tag, array words, unused array old, output dst. Map words xor tag.
Submit only source once via ./put in this folder with a quoted heredoc. No other commands. Finish with only done.
"""
MODELS=["astra","sol"]*3
random.Random(329).shuffle(MODELS)
SLOTS={f"{i:02}":m for i,m in enumerate(MODELS,1)}
CONTROL=parse((HERE/"control.rill").read_text())
ROUTES=("x86-64","avx2","aarch64")


def test(funcs):
    if build.header(funcs)!=build.header(CONTROL):
        return dict(error="header")
    output={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/"api.h").write_text(build.header(funcs))
        for target in ROUTES:
            asm=build.assemble(funcs,"auto",target,4)[0]
            (d/"lib.s").write_text(asm)
            runner=build.runner(target)
            sp.run([build.compiler(target),"-O2",*(["-static"] if runner else []),"-I",d,
                    HERE/"caller.c",d/"lib.s","-o",d/"test"],check=True,timeout=60)
            p=sp.run([*runner,d/"test"],text=True,capture_output=True,timeout=10)
            output[target]=dict(assembly=digest(asm),passed=p.returncode==0 and p.stdout=="520\n")
    return output


def freeze():
    reference=test(CONTROL)
    for wrong in ("x-5*y","pixels if pixels<low else high","samples+factor","old^tag"):
        original=(HERE/"control.rill").read_text()
        expr=("y-5*x" if wrong=="x-5*y" else "samples*factor" if wrong=="samples+factor"
              else "words^tag" if wrong=="old^tag" else "low if pixels<low else high if pixels>high else pixels")
        if any(v["passed"] for v in test(parse(original.replace(expr,wrong))).values()):
            raise ValueError(wrong)
    if not all(v["passed"] for v in reference.values()):
        raise ValueError(reference)
    return dict(models=SLOTS,card=digest(SKILL+BRIEF),prompt=PROMPT,
        reference=reference,header=digest(build.header(CONTROL)),
        files={str(p.relative_to(ROOT)):digest(p.read_text()) for p in
          (HERE/"test.py",HERE/"caller.c",HERE/"control.rill",ROOT/"agent/kernel.py",ROOT/"skills/rill-k/SKILL.md")})


def prepare(root):
    for k in SLOTS:
        d=root/k
        d.mkdir(parents=True)
        (d/"card").write_text(SKILL+BRIEF)
        script=d/"put"
        script.write_text('#!/bin/sh\nset -Ce\ncat > answer\necho received\n')
        script.chmod(0o700)


def collect(root=None):
    rows={}
    prev=json.loads((HERE/"results.json").read_bytes()) if root is None else None
    for k,model in SLOTS.items():
        if root:
            if (root/k/"card").read_text()!=SKILL+BRIEF:
                raise ValueError(k)
            file=root/k/"answer"
            text=file.read_text() if file.exists() else ""
        else:
            text=prev[k]["source"]
        try:
            result=test(compile_source(text)[1]) if len(text.strip().splitlines())==4 else dict(error="lines")
        except Error as e:
            result=dict(error=e.info["code"])
        parts=[PROMPT.format(k),"cat card",SKILL,BRIEF,"./put",text,"received\n","done"]
        if not text:
            parts=parts[:4]+parts[-1:]
        costs={enc:dict(skill=ns[2],visible=sum(ns),source=ns[5] if text else 0)
               for enc,ns in counts(parts).items()}
        rows[k]=dict(model=model,source=text,result=result,tokens=costs)
    if prev is not None and prev!=rows:
        raise ValueError("archive changed")
    return rows


if __name__=="__main__":
    cmd,*args=sys.argv[1:]
    if cmd=="prepare": prepare(Path(args[0]))
    else:
        actions={"freeze":freeze,"collect":lambda:collect(Path(args[0])),"replay":collect}
        print(json.dumps(actions[cmd](),indent=2))
