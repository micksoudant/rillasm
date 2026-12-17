"""Snapshot full submissions and return one common, blind public check."""
import json
from pathlib import Path
import re
import subprocess as sp
import sys
sys.dont_write_bytecode=True
from agent.dense import parse, unpack, Error

def compile_source(mode,src):
    if mode!="plain":
        if re.search(r"\bu64\s*\(",src) or (mode=="han" and re.search(r"\bU\s*\(",src)):
            raise ValueError("use the assigned cast spelling")
        src=unpack(src,mode)
    parse(src)
    return src


def submit(task,src,mode):
    try:
        program=compile_source(mode,src)
    except Error as err:
        return err.info["code"]+" "+err.info["message"]
    except (ValueError,SyntaxError,RecursionError) as err:
        return str(err)
    p=sp.run([sys.executable,"skills/rillasm/scripts/rill.py","build","-","-o","trial"],input=program.encode(),capture_output=True)
    if p.returncode: return "build failed"
    sample=b"\x00\x03\x02\xff\xff\x01\xff"
    expected=dict(A=4098,B=3,C=2)[task]
    try:
        p=sp.run(["./trial"],input=sample,capture_output=True,timeout=2)
    except sp.TimeoutExpired:
        return "sample timeout"
    if p.returncode==0 and p.stdout==f"{expected}\n".encode(): return "pass"
    return f"sample 00 03 02 ff ff 01 ff expected {expected}, status {p.returncode}, stdout {p.stdout[:40]!r}"


if __name__=="__main__":
    task=sys.argv[1]
    assert task in ("A","B","C")
    src=Path(task+".src").read_text()
    dest=Path(task+".json")
    rows=json.loads(dest.read_text()) if dest.exists() else []
    if len(rows)>=2 or (rows and rows[-1]["feedback"]=="pass"):
        sys.exit("locked")
    reply=submit(task,src,Path("mode").read_text().strip())
    rows.append(dict(source=src,feedback=reply))
    dest.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
    print(reply)
