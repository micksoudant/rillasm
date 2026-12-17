"""Recalculate the archived peer results and compare checkout output to the control."""
import json
from pathlib import Path
import random
import subprocess as sp
import tempfile
from compare import HERE, ROOT, REV, EXT, TABLES, SIZES, control, digest, stats, tokens


def verify(row,n):
    if len(row["samples"])!=n or row!=stats(row["samples"]):
        raise ValueError("Invalid sample count, median or MAD")


def check(ok):
    if not ok:
        raise ValueError("Evidence mismatch")


def verify_all(d):
    rill=control(d)
    current=ROOT/"rill"
    data=random.Random(217).randbytes(max(SIZES))
    for file in ("first","tuned","repeat"):
        result=json.loads((HERE/(file+".json")).read_text())
        check(result["revision"]==REV and result["input"]==digest(data))
        check(result["script"]==digest((HERE/"compare.py").read_bytes()))
        for name,table in TABLES.items():
            task=result["tasks"][name]
            src={k:((d/"demos" if k=="rill" else HERE/"tuned" if result["tuned"] else HERE)/f"{name}.{ext}").read_text()
                 for k,ext in EXT.items()}
            check(task["tokens"]==tokens(src))
            for k in EXT:
                check(task["source"][k]==digest(src[k].encode()))
                verify(task["build_ms"][k],9)
            for n in SIZES:
                run=task["run_ms"][str(n)]
                check(run["expected"]==digest(data[:n].translate(table)))
                for k in EXT:
                    verify(run["timings"][k],15)
    arrays=json.loads((HERE/"arrays/result.json").read_text())
    check(arrays["revision"]==REV)
    for name,value in arrays["files"].items():
        check(value==digest(((d/"demos" if name.endswith(".rk") else HERE/"arrays")/name).read_bytes()))
    for file,variants in (("arrays/result",6),("unroll",2),("hint",3),("function",3)):
        report=json.loads((HERE/(file+".json")).read_text())
        check(report["revision"]==REV and len(report["ns_per_call"])==6)
        for row in report.get("gcc_ms",{}).values():
            verify(row,9)
        for task in report["ns_per_call"].values():
            check(len(task)==variants)
            for row in task.values():
                verify(row,21)
    for name in (*TABLES,"kernels"):
        src=Path("demos")/(name+".rk")
        expected=(d/src).read_bytes()
        if name=="kernels":
            expected=expected.replace(b"x>k?k:x",b"min(x,k)")
        check((ROOT/src).read_bytes()==expected)
        if name=="kernels":
            for target in ("x86-64","avx2"):
                args=["--target",target]
                check(sp.check_output([rill,"asm",d/src,*args])==sp.check_output([current,"asm",ROOT/src,*args]))
        else:
            for driver,path in ((rill,d/"old"),(current,d/"new")):
                sp.run([driver,"build",d/src,"-o",path],check=True)
            check((d/"old").read_bytes()==(d/"new").read_bytes())


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify_all(Path(tmp).resolve())
    print("Verified peer samples, filter tokens and hashes, array sources and unchanged RillASM output.")
