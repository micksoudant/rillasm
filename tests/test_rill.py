import ctypes as C
import json
from pathlib import Path
import random
import resource
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"skills/rillasm/scripts"))
import build
from language import Error, parse
from tune import verify, tag_symbols

EX = ROOT/"examples"
AVX = unittest.skipUnless(build.cpu_avx2(), "requires AVX2")


def cli(*args, src="", ok=True):
    p = sp.run([str(ROOT/"rill"), *args], input=src, text=True, capture_output=True,
               timeout=30, cwd=ROOT)
    if ok and p.returncode:
        raise AssertionError(p.stderr or p.returncode)
    return p


class Language(unittest.TestCase):
    def test_bad_programs(self):
        cases = [
            ("import os", "E_TOP"),
            ("def f(a): return sum(a[0])", "E_LANE"),
            ("def f(a): return sum(a / 2)", "E_OP"),
            ("def f(a): return sum(a + 4294967296)", "E_LITERAL"),
            ("def f(a): return sum(1.0)", "E_LITERAL"),
            ("def f(a): store(a, a)", "E_LANE"),
            ("def f(a, b: u64): return sum(a+b)", "E_WIDTH"),
            ("def f(a: u32) -> u64: return a", "E_MISMATCH"),
            ("def f(a: u32) -> u32: print(a)", "E_EFFECT"),
            ("def f(a: u32) -> u32: a = 1", "E_RETURN"),
            ("def f(a: In[u8]) -> void: a[0] = 4", "E_ACCESS"),
            ("def f(a: Out[u8]) -> void: print(a[0])", "E_ACCESS"),
            ("def f() -> void: x: Buf[u64] = zeros(65536)", "E_STACK"),
            ("def f() -> void: x: Buf[u8] = zeros(-1)", "E_SIZE"),
            ("def f(x: u8) -> u8: return x\ndef f(x: u8) -> u8: return x", "E_DUP"),
            ("def f(x: u8) -> u8: return u8(1.5)", "E_LITERAL"),
            ("def f() -> u64: return __import__('os')", "E_CALL"),
            ("def main() -> u32:\n    for i in range(3): i = 8\n    return 0", "E_ASSIGN"),
            ("def f(a,b): store(a,b)\ndef g() -> void:\n    x: Buf[u32] = zeros(4)\n    f(x,x)", "E_ALIAS"),
            ("def f(a,b): store(a,b)\ndef g() -> void:\n    x: Buf[u32] = zeros(4)\n    y: Buf[u32] = zeros(3)\n    f(x,y)", "E_LENGTH"),
        ]
        for src, code in cases:
            with self.subTest(src=src):
                with self.assertRaises(Error) as err:
                    parse(src)
                self.assertEqual(err.exception.info["code"], code)

    def test_json(self):
        p = cli("check", "-", "--json", src="def f(count: u64) -> u64:\n    return cont", ok=False)
        self.assertEqual(p.returncode, 1)
        err = json.loads(p.stderr)["error"]
        self.assertEqual((err["line"], err["column"], err["code"]), (2, 12, "E_UNKNOWN"))
        self.assertIn("count", err["hint"])
        info = json.loads(cli("check", EX/"kernels.rill", "--json").stdout)
        self.assertIn("uint64_t count", info["functions"]["dot"]["abi"])

    def test_same_code(self):
        a = parse("def dot(a,b): return sum(a*b)")
        b = parse("@kernel\ndef dot(a: In[u32], b: In[u32]) -> u32: return sum(a*b)")
        for backend in ("gcc", "direct"):
            self.assertEqual(build.assemble(a, backend, "avx2", 4), build.assemble(b, backend, "avx2", 4))

    def test_assembly_warnings(self):
        for file in ("kernels", "filters", "demo"):
            asm = cli("asm", EX/(file+".rill"), "--target", "avx2").stdout
            self.assertEqual(asm.count(".note.GNU-stack"), 1)
            build.gcc(["-c", "-Wa,--fatal-warnings", "-x", "assembler", "-", "-o", "/dev/null"], asm)

    def test_reject_isa(self):
        with self.assertRaises(Error):
            build.assemble(parse("def f(x): return sum(x)"), "direct", "x86-64", 1)

    def test_fallback(self):
        funcs = parse("def f(a,b,c,d,e,f): return sum(a+b+c+d+e+f)")
        self.assertEqual(build.assemble(funcs, "auto", "avx2", 4)[1], {"f":"gcc"})

    def test_source_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"a.rill"
            f.write_text("def f(a): return sum(a)")
            self.assertEqual(cli("asm", f, "-o", f, ok=False).returncode, 1)
            self.assertTrue(f.read_text().startswith("def "))


class Executables(unittest.TestCase):
    def test_demo(self):
        for target in ["x86-64", "native"]:
            self.assertEqual(cli("run", EX/"demo.rill", "--target", target).stdout, "884\n12\n")

    def test_stdin(self):
        self.assertEqual(cli("run", EX/"lines.rill", src="\nhello\nworld").stdout, "2\n")

    def test_control(self):
        source = (EX/"filters.rill").read_text() + """
def main() -> u32:
    x: Buf[u8] = zeros(10)
    x[5] = 9
    print(find(x, 9))
    print(find(x, 1))
    print(fib(12))
    a: Buf[f32] = zeros(4)
    b: Buf[f32] = zeros(4)
    a[2] = 3.25
    scale(b, a, 2.0)
    print(b[2])
    return 0
"""
        self.assertEqual(cli("run", "-", src=source).stdout, "5\n10\n144\n6.5\n")

    def test_integer_contract(self):
        src = """def main() -> u32:
    x: u8 = 255
    y: u32 = 4294967295
    z: u64 = 18446744073709551615
    print(x * x)
    print(y + 2)
    print(z + 1)
    print(x << 9)
    print(y >> 32)
    print(z // 2)
    print(u32(z))
    return 0
"""
        self.assertEqual(cli("run", "-", src=src).stdout.split(),
                         "1 1 0 254 4294967295 9223372036854775807 4294967295".split())

    def test_traps(self):
        for body in ["x: u32 = 1 // 0\n    print(x)", "a: Buf[u32] = zeros(3)\n    print(a[3])"]:
            src = f"def main() -> u32:\n    {body}\n    return 0"
            with tempfile.TemporaryDirectory() as d:
                exe = Path(d)/"prog"
                cli("build", "-", "-o", exe, src=src)
                p = sp.run([exe], cwd=d, preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CORE, (0,0)))
                self.assertLess(p.returncode, 0)

    @AVX
    def test_folded_reductions(self):
        src="def twice(a): return sum(a+a)\ndef scaled(a,b:u32): return sum((a+a)*b)\ndef total(a): return sum(a)"
        report=json.loads(cli("tune","-","--sizes","65","--brief",src=src).stdout)
        self.assertEqual(report["verified_lengths"],78)
        self.assertEqual(len(report["results"]),3)

    @AVX
    def test_tune_and_abi(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            p = cli("tune", EX/"kernels.rill", "--sizes", "31", "--emit-best", d/"best.s", "--brief")
            self.assertEqual(len(json.loads(p.stdout)["results"]), 4)
            cli("header", EX/"kernels.rill", "-o", d/"api.h")
            (d/"caller.c").write_text("""#include "api.h"
int main(void) {
    uint32_t a[] = {0xffffffffu,2,3}, b[] = {4,5,6}, out[3];
    rill_mix(out, a, b, 2, 3);
    return rill_dot(a,b,3)!=24 || out[0]!=2 || out[1]!=9 || out[2]!=12;
}
""")
            sp.run(["gcc", "-std=c11", "caller.c", "best.s", "-o", "test"], cwd=d, check=True)
            sp.run(["./test"], cwd=d, check=True)

    @AVX
    def test_agent_kernel(self):
        src = ROOT/"tests/agent/ssd.rill"
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            cli("header", src, "-o", d/"ssd.h")
            for backend, width in [("gcc", 1)] + [("direct", i) for i in [1,2,4,8]]:
                cli("asm", src, "--backend", backend, "--unroll", str(width),
                    "--target", "avx2", "-o", d/"ssd.s")
                sp.run(["gcc", "-O3", "-Wa,--fatal-warnings", "-I", d, ROOT/"tests/agent/test.c",
                        "ssd.s", "-o", "test"], cwd=d, check=True)
                sp.run(["./test"], cwd=d, check=True, capture_output=True)

    @AVX
    def test_random_differential(self):
        rng = random.Random(183)
        def expr(depth):
            if depth == 0:
                return rng.choice(["a", "b", "c", "k", "0", "1", "4294967295"])
            return f"({expr(depth-1)} {rng.choice('+-*&|^')} {expr(depth-1)})"
        src = ["def rill_factor(a, k: u32): return sum(k * a * 4294967295)",
               "def identity(a): return sum(a)",
               "def fill(out, k: u32): store(out, k)",
               "def other(a, b, k: u32, c, out): store(out, a ^ b ^ k ^ c)"]
        for i in range(24):
            x = expr(3)
            src.append(f"def map{i}(out, a, b, c, k: u32): store(out, {x})" if i%2 else
                       f"def red{i}(a, b, c, k: u32): return sum({x})")
        funcs = parse("\n".join(src))
        with tempfile.TemporaryDirectory() as d:
            for tag in ["gcc", "u1", "u2", "u4", "u8"]:
                asm, _ = build.assemble(funcs, "gcc" if tag == "gcc" else "direct", "avx2",
                                        1 if tag=="gcc" else int(tag[1]))
                # Give each candidate a distinct export prefix for the oracle.
                asm = tag_symbols(asm, "test")
                path = d + "/" + tag + ".so"
                build.gcc(["-shared", "-x", "assembler", "-", "-o", path], asm)
                lib = C.CDLL(path)
                for f in funcs.values():
                    verify(lib, f, ["test"], [*range(70), 127, 128, 129, 513])


if __name__ == "__main__":
    unittest.main()
