"""Run only after manually reviewing trusted submissions. Invoke in an isolated project copy."""
import importlib.util
import os
from pathlib import Path
import subprocess as sp
import sys

mode = sys.argv[1]
spec = importlib.util.spec_from_file_location("draft","draft.py")
draft = importlib.util.module_from_spec(spec)
spec.loader.exec_module(draft)
function = draft.build if mode=="primary" else draft.rebuild
assert function(iter(()))==[]

def series():
    calls = [
        ("raw 1","rise(x):u16->u64=x*3",None, 3),
        ("other","rise(x):u16->u64=x*5",None, 5),
        ("raw 1","rise(x):u16->u64=x*7",None, 7),
        ("raw 1","rise(x):u16->u64=x/0","E_DIVISOR",7),
        ("other","rise(x):u16->u16=x*7","E_WIDTH",5),
        ("other","rise(x):u16->u64=x*9",None, 9),
        ("raw 1","rise(x):u16->u64=x*2",None, 2),
    ]
    if mode=="reserved":
        calls = [
            ("new signal","rise(x):u16->u16=x*4","E_WIDTH",None),
            ("new signal","rise(x):u16->u64=x*4",None,4),
            ("old","rise(x):u16->u64=x*6",None,6),
            ("new signal","rise(x):u16->u64=x/0","E_DIVISOR",4),
            ("new signal","rise(x):u16->u16=x*8","E_WIDTH",4),
            ("old","rise(x):u16->u64=x*2",None,2),
            ("new signal","rise(x):u16->u64=x*8",None,8),
        ]
    for name,text,error,value in calls:
        source = Path(name+".rk")
        output = Path(name+".o")
        source.write_text(text+"\n")
        os.utime(source,ns=(1000000000,1000000000))
        prior = output.read_bytes() if output.exists() else None
        yield str(source), str(output)
        assert source.read_text()==text+"\n"
        if value is None:
            assert not output.exists()
            continue
        if error:
            assert output.read_bytes()==prior
        sp.run(["gcc","-O2","caller.c",output,"-o","check"],check=True)
        sp.run(["./check",str(value)],check=True)

expected = [None,None,None,"E_DIVISOR","E_WIDTH",None,None]
if mode=="primary":
    expected = [item is None for item in expected]
else:
    expected = ["E_WIDTH",None,None,"E_DIVISOR","E_WIDTH",None,None]
actual = function(series())
assert actual==expected and list(map(type,actual))==list(map(type,expected)),actual
