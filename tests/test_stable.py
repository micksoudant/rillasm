"""Public contract fixtures. Run from a checkout or an unpacked source release."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "bench/stable"
RILL = ROOT / "rill"


class Stable(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="RillASM release ")
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def cli(self, *args, data=b""):
        return sp.check_output([RILL, *args], input=data, cwd=self.d, timeout=30)

    def test_native_author(self):
        for mode in ([], ["--dev"]):
            self.cli("app", B/"caller.ra", B/"answer.ra", "--emit", "exe", "-o", "test", *mode)
            sp.run([self.d/"test"], check=True, timeout=10)

    def test_kernel_authors(self):
        for file in ("astra.rk", "sol.rk"):
            self.cli("check", B/file, "--against", B/"astra.rk")
            self.cli("header", B/file, "-o", "api.h")
            self.cli("obj", B/file, "-o", "kernel.o")
            sp.run(["gcc", "-std=c11", "-Werror", "-O2", "-I.", B/"oracle.c", "kernel.o", "-o", "test"],
                   cwd=self.d, check=True, timeout=20)
            sp.run([self.d/"test"], check=True, timeout=10)

    def test_abi_change_and_bad_operands_rejected(self):
        base = (B/"astra.rk").read_text()
        for bad in (base.replace("$floor", "floor"), base.replace("u64", "u32"),
                    base.replace("data*3", "dst*3"), base.replace("data*3", "data/0")):
            r = sp.run([RILL, "check", "-", "--against", B/"astra.rk", "--json"],
                       input=bad.encode(), cwd=self.d, capture_output=True, timeout=10)
            self.assertNotEqual(r.returncode, 0)
            self.assertFalse(json.loads(r.stderr)["ok"])

    def test_grouped_and_float(self):
        self.cli("header", B/"lanes.rk", "-o", "api.h")
        self.cli("obj", B/"lanes.rk", "-o", "lanes.o")
        (self.d/"lanes.c").write_text("""
#include "api.h"
#include <assert.h>
void rill_clipped(uint32_t *, const uint32_t *, uint32_t, uint64_t);
void rill_step(const float *, float *, uint64_t);
int main(void) {
    uint32_t x[] = {0, 256, UINT32_MAX}, y[3];
    rill_clipped(y,x,255,3);
    assert(y[0]==0 && y[1]==255 && y[2]==255);
    float v[] = {16777216,16777218}, w[2];
    rill_step(v,w,2);
    assert(w[0]==16777216 && w[1]==16777220);
}
""")
        sp.run(["gcc", "-std=c11", "-Werror", "-O2", "lanes.c", "lanes.o", "-o", "test"],
               cwd=self.d, check=True, timeout=20)
        sp.run([self.d/"test"], check=True, timeout=10)

    def test_streams(self):
        for name in ("count", "posterize"):
            self.cli("build", B/f"{name}.rk", "-o", "filter")
            for n in (0, 15, 16, 17, 65535, 65536, 65537):
                xs = (bytes(range(256))*257)[:n]
                expected = (f"{sum(x>127 for x in xs)}\n".encode() if name=="count"
                            else bytes((x>>6)*85 for x in xs))
                self.assertEqual(sp.check_output([self.d/"filter"], input=xs, timeout=10), expected)


if __name__ == "__main__":
    unittest.main()
