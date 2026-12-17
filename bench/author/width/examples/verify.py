"""Compare installed skill, typed programs, headers and four assembly targets."""
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import check as grader


def verify(d):
    root=grader.ROOT
    old=sp.check_output(["git","archive",grader.BASE,"rill","compiler"],cwd=root)
    sp.run(["tar","-xf","-","-C",d],input=old,check=True)
    sys.path.insert(0,str(d/"compiler"))
    from core import parse
    from emit import assemble,header
    answers=json.loads((HERE/"answers.json").read_text())
    reference=answers["1"][1].splitlines()
    if len(answers)!=6 or len(reference)!=10:
        raise ValueError("unexpected holdout size")
    for slot,(_,src) in answers.items():
        lines=src.splitlines()
        if len(lines)!=10:
            raise ValueError(slot)
        for actual,expected in zip(lines,reference):
            if parse(actual)!=parse(expected) or header(parse(actual))!=header(parse(expected)):
                raise ValueError((slot,actual))
    # Compare every distinct source (including trailing spaces) to the archived
    # compiler. Identical replies share a cache only after text equality.
    targets=("portable","x86-64","avx2","aarch64")
    for i,expected in enumerate(reference):
        for target in targets:
            baseline=assemble(parse(expected),target,"auto",4)
            for source in {x.splitlines()[i] for _,x in answers.values()}:
                current=sp.check_output([root/"rill","asm","-","--target",target],
                                        input=source,text=True)
                if current!=baseline:
                    raise ValueError((target,source))
    print("60 declarations checked, four targets, identical typed operations, headers and assembly.")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Path(tmp).resolve())
