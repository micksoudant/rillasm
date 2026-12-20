"""Opt-in checks for the review experiment. Only compile trusted, fixed demos."""
import ctypes
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

import review

REFERENCE = Path(os.environ.get("RILL_REFERENCE", review.ROOT))
MASK64 = (1 << 64) - 1


def rotate(byte):
    for alphabet in (b"ABCDEFGHIJKLMNOPQRSTUVWXYZ", b"abcdefghijklmnopqrstuvwxyz"):
        if byte in alphabet:
            return alphabet[(alphabet.index(byte) + 13) % 26]
    return byte


def native_values(directory, demo, mapping):
    obj = directory / (demo + ".o")
    lib = obj.with_suffix(".so")
    subprocess.run([REFERENCE / "rill", "obj", REFERENCE / f"demos/{demo}.rk",
                    "--target", "x86-64", "-o", obj], check=True)
    subprocess.run(["gcc", "-shared", obj, "-o", lib], check=True)
    main = ctypes.CDLL(str(lib)).rill_main
    byte_pointer = ctypes.POINTER(ctypes.c_uint8)
    if mapping:
        main.argtypes = [byte_pointer, byte_pointer, ctypes.c_uint64]
        main.restype = None
        buffer = ctypes.c_uint8 * 256
        output = buffer()
        main(buffer(*range(256)), output, 256)
        return list(output)
    main.argtypes = [byte_pointer, ctypes.c_uint64]
    main.restype = ctypes.c_uint64
    return [main(ctypes.byref(ctypes.c_uint8(x)), 1) for x in range(256)]


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.evaluator = cls.work / "evaluate"
        subprocess.run(["rustc", "--edition=2021", "-D", "warnings",
                        review.HERE / "evaluate.rs", "-o", cls.evaluator], check=True)

    def report(self, *sources):
        return review.document(sources, self.evaluator)

    def values(self, source):
        p = self.report(source)["programs"][0]
        return list(map(int, p["nodes"][p["root"]]["values"]))

    def test_native_reference(self):
        for name, mapping, oracle in (
            ("rot13", True, rotate), ("posterize", True, lambda x: (x // 64) * 85),
            ("count", False, lambda x: int(x >= 128)), ("energy", False, lambda x: x ** 2),
        ):
            with self.subTest(demo=name):
                source = (REFERENCE / f"demos/{name}.rk").read_bytes()
                expected = list(map(oracle, range(256)))
                self.assertEqual(self.values(source), expected)
                self.assertEqual(native_values(self.work, name, mapping), expected)

    def test_generated_expressions(self):
        # Build the oracle before the parser can simplify the source.
        rng = random.Random(44)
        for prefix, bits in ((":=", 8), ("u64=", 64)):
            mask = (1 << bits) - 1
            cases = {
                "+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b,
                "/": lambda a, b: a // b, "%": lambda a, b: a % b,
                "&": lambda a, b: a & b, "|": lambda a, b: a | b, "^": lambda a, b: a ^ b,
                "<<": lambda a, b: a << (b % bits), ">>": lambda a, b: a >> (b % bits),
                "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
                ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
                ">": lambda a, b: a > b, "<": lambda a, b: a < b, "min": min, "max": max,
            }
            for op, function in cases.items():
                for _ in range(4):
                    k = rng.randrange(1, 256)
                    a, b = f"(x-{k})", str(k) if op in ("/", "%") else "(x+1)"
                    expr = f"{op}({a},{b})" if op in ("min", "max") else f"{a}{op}{b}"
                    source = f"{prefix}x<{k}?({expr}):x*{mask}".encode()
                    with self.subTest(source=source):
                        expected = []
                        for x in range(256):
                            right = k if op in ("/", "%") else (x + 1) & mask
                            result = function((x - k) & mask, right) if x < k else x * mask
                            expected.append(result & mask)
                        self.assertEqual(self.values(source), expected)

    def test_rewrite(self):
        for source in (b":=x>42?0:1", b"u64=x&255", b"main(a,!b):u8:=a-0"):
            p = self.report(source)["programs"][0]
            self.assertIsNotNone(p["before"])
            self.assertEqual(p["before"]["nodes"][-1]["values"], p["nodes"][-1]["values"])
        self.assertIsNone(self.report(b"u64=x/8")["programs"][0]["before"])
        with self.assertRaisesRegex(ValueError, "byte 127"):
            review.check_equivalence(self.values(b"u64=x>127"), self.values(b"u64=x>=127"))

    def test_buffer_replay(self):
        for name in ("energy","rot13"):
            path = REFERENCE / f"demos/{name}.rk"
            table = self.values(path.read_bytes())
            program = self.work / name
            subprocess.run([REFERENCE/"rill","build",path,"--target","x86-64","-o",program], check=True)
            for length in (0,1,15,16,17,31,32):
                data = bytes((i*73+82)%256 for i in range(length))
                values = [table[i] for i in data]
                result = subprocess.check_output([program], input=data)
                if name == "energy":
                    self.assertEqual(int(result),sum(values)&MASK64)
                else:
                    self.assertEqual(result,bytes(values))

    def test_comparison(self):
        report = self.report(b"u64=x>127", b"u64=x>=127")
        self.assertEqual(report["changes"], [127])
        self.assertIn("Byte 127  0 -> 1", review.render(report, "text"))
        self.assertEqual(self.report(b":=x", b":=x+0")["changes"], [])
        self.assertEqual(self.report(b":=x", b":=x+1")["changes"], list(range(256)))
        self.assertEqual(self.values(b"main(a):u8->u64=a-1")[0], MASK64)
        self.assertEqual(self.values(b"main(a,!b):u8:=a-1")[0], 255)

    def test_document(self):
        report = self.report(b"\r\n:=x<2?x:0\r\n")
        self.assertEqual(report["programs"][0]["line"], 2)
        self.assertEqual(report["stage"], "checked-and-simplified")
        self.assertEqual(json.loads(review.render(report, "json")), report)
        html = review.render(report, "html")
        self.assertNotIn("x<2", html)
        self.assertNotIn("@DOCUMENT@", html)
        payload = html.split('id="data">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(payload), report)

    def test_reproducibility(self):
        for fmt in ("json", "html", "text"):
            copies = []
            for name in ("one", "two"):
                directory = self.work / name
                directory.mkdir(exist_ok=True)
                source = directory / (name + ".rk")
                source.write_bytes(b":=x>42?0:1\n")
                copies.append(subprocess.check_output([
                    "python3", "-B", review.HERE / "review.py", "--evaluator",
                    self.evaluator, "--format", fmt, source], cwd=directory))
            self.assertEqual(*copies)

    def test_invalid_sources(self):
        for source in (b"", b":=x/0", b":=missing", b"\xff", b"f(a):u8=a",
                       b":=x\nf(a):u8=a"):
            with self.assertRaises((ValueError, review.core.Error)):
                self.report(source)
        with self.assertRaises(ValueError):
            self.report(b":=x", b"u64=x")

    def test_invalid_rows(self):
        for rows in ("u16\nload", "u8", "u8\nconst 256", "u64\nload\n+ 0 1",
                     "u8\nload\n? 0 0", "u8\nload\nconst 0\n/ 0 1", "u8\nselect 0"):
            result = subprocess.run([self.evaluator], input=rows, text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
