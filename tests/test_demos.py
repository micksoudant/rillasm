"""Check complete 2.0 byte filters against independent lookup tables."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RILL = ROOT / "rill"
TABLES = {
    "rot13": bytes.maketrans(
        b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm",
    ),
    "posterize": bytes(level for level in (0, 85, 170, 255) for _ in range(64)),
}


class DemoTests(unittest.TestCase):
    def invoke(self, *args, data=b""):
        result = subprocess.run(args, input=data, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_run_all_bytes(self):
        data = bytes(range(256))
        for name, table in TABLES.items():
            with self.subTest(demo=name):
                source = ROOT / "demos" / (name + ".rk")
                self.assertEqual(self.invoke(RILL, "run", source, data=data), table)

    def test_public_counter_edit(self):
        checker = ROOT / "tools/check_counter.py"
        data = bytes((0, 127, 128, 255))
        self.assertEqual(self.invoke(RILL, "run", ROOT/"demos/count.rk", data=data), b"2\n")
        with tempfile.TemporaryDirectory(prefix="counter trial ") as d:
            src = Path(d)/"inclusive.rk"
            for rule in ("x>=127", "x>126"):
                src.write_text("u64="+rule+"\n")
                out = self.invoke(sys.executable, checker, src, "--rill", RILL)
                self.assertEqual(out.splitlines()[1:], [b"sample 3", b"126 0", b"127 1",
                                 b"empty 0", b"all bytes 129", b"tail 33025"])
            for rule in ("x>127", "x>=126", "x==127?3:0"):
                src.write_text("u64="+rule+"\n")
                r = subprocess.run([sys.executable, checker, src], capture_output=True, timeout=30)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn(b"expected", r.stderr)

    def test_native_filters(self):
        data = random.Random(147).randbytes(2**20 + 37)
        with tempfile.TemporaryDirectory(prefix="rill demos ") as tmp:
            for name, table in TABLES.items():
                source = ROOT / "demos" / (name + ".rk")
                exe = Path(tmp) / name
                self.invoke(RILL, "build", source, "-o", exe)
                for n in (0, 1, 15, 16, 17, 31, 32, 33, 65535, 65536, 65537, len(data)):
                    with self.subTest(demo=name, length=n):
                        actual = self.invoke(exe, data=data[:n])
                        self.assertEqual(len(actual), n)
                        self.assertEqual(actual, data[:n].translate(table))
