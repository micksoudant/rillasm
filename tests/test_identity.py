"""Unsigned zero-distance shifts after validation, including widened sums."""
import json
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1]/"rill"


class Identity(unittest.TestCase):
    def test_widths(self):
        declarations,plain = [],[]
        for width in (8,16,32,64):
            for i,expr in enumerate(("x/1","x>>0",f"x<<{width}",f"x>>({width}+{width})")):
                prefix = f"f{width}_{i}(x,!dst):u{width}:="
                declarations.append(prefix+expr)
                plain.append(prefix+"x")
        def emitted(lines):
            return sp.check_output([RILL,"c","-"],input="\n".join(lines),text=True,timeout=10)
        self.assertEqual(emitted(declarations),emitted(plain))

    def test_validation(self):
        for expr,code in (("x/(1+0)","E_DIVISOR"),("x/0","E_DIVISOR"),
                          ("x<<256","E_EXPR"),("x>>(bad*0)","E_INPUT")):
            with self.subTest(expr=expr):
                p = sp.run([RILL,"check","-","--json"],input=":="+expr,
                           text=True,capture_output=True,timeout=10)
                self.assertEqual(p.returncode,1)
                self.assertEqual(json.loads(p.stderr)["error"]["code"],code)

    def test_wide_abi(self):
        src = "wide(x,$bias):u8->u64=((x<<8)+bias)/1>>64"
        abi = json.loads(sp.check_output([RILL,"check","-","--json"],input=src,text=True))
        self.assertEqual(abi["abi"]["wide"],
                         "uint64_t rill_wide(const uint8_t *restrict v_x, uint8_t v_bias, uint64_t count)")
        with tempfile.TemporaryDirectory() as d:
            for mode,path in (("header","api.h"),("obj","wide.o")):
                sp.run([RILL,mode,"-","-o",path],cwd=d,input=src,text=True,check=True,timeout=10)
            host = """
#define count 64
#define v_bias 42
#include "api.h"
int main(void) {
    uint8_t x[] = {255,1,0};
    return rill_wide(x,3,3) != 65545 || rill_wide(x,3,0) != 0;
}
"""
            sp.run(["gcc","-std=c11","wide.o","-x","c","-","-o","caller"],
                   cwd=d,input=host,text=True,check=True,timeout=10)
            sp.run(["./caller"],cwd=d,check=True,timeout=10)

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 ABI")
    def test_direct_square(self):
        with tempfile.TemporaryDirectory() as d:
            sp.run([RILL,"build","-","--target","x86-64","--backend","direct","-o","square"],
                   cwd=d,input="u64=(x*x/1<<64)>>128",text=True,check=True,timeout=10)
            data = bytes(range(256))*256+b"\xff\x01\x80"
            out = sp.check_output(["./square"],cwd=d,input=data,timeout=10)
            self.assertEqual(int(out),sum(x*x for x in data))
