"""Regression cases for --against, including boundary widths and batch errors."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

RILL = Path(__file__).resolve().parents[1] / "rill"


class InterfaceHint(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def invoke(self, *args, status=1, stdin=""):
        result = subprocess.run([RILL, *args], cwd=self.root, text=True, input=stdin,
                                capture_output=True, timeout=15)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def files(self, baseline, edit):
        (self.root/"base.rk").write_bytes(baseline.encode())
        (self.root/"edit.rk").write_bytes(edit.encode())

    def error(self):
        result = self.invoke("check","edit.rk","--against","base.rk","--json")
        payload = json.loads(result.stderr)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["code"], "E_ABI")
        return payload["error"]

    def test_width_and_location(self):
        self.files("unchanged(x):u8=x\r\n\r  score(x):u16->u64=x*93457",
                   "\nscore(x):u16=x*x\nunchanged(x):u8=x")
        error = self.error()
        self.assertEqual((error["file"],error["line"],error["column"]),("edit.rk",2,1))
        self.assertEqual(error["hint"],"Expected score(x):u16->u64=")
        text = self.invoke("check","edit.rk","--against","base.rk").stderr
        self.assertNotIn("93457",text)
        self.assertIn(error["hint"],text)

    def test_roles_stream_and_grouped(self):
        for prefix, body, edit in [
            ("p(x,$b,!out):u8:=", "x+b", "p(!out,x,b):u8:=x+b"),
            ("step yx=", "x+y", "step xy=x+y"),
            (":=", "x==3", "u64=x==3"),
            ("u64 =", "x<127", ":=x<127"),
            ("q(x):u8->u32=", "x", "q(x):u8->u64=x"),
        ]:
            with self.subTest(prefix=prefix):
                self.files(prefix+body,edit)
                self.assertEqual(self.error()["hint"], "Expected "+prefix)

    def test_match_despite_spelling_and_order(self):
        self.files("dot yx=x*y\nclip xk:=min(x,k)",
                   "clip(!o,x,$k):u32:=max(x,k)\ndot(y,x):u32=x+y")
        self.invoke("check","edit.rk","--against","base.rk",status=0)

    def test_sig_mixed_endings(self):
        self.files(" \rfirst a=a\r\n\n\tsecond(x):u8->u32=x\rthird xk:=x+k","")
        result = self.invoke("sig","base.rk",status=0)
        self.assertEqual(result.stdout,"first a=\nsecond(x):u8->u32=\nthird xk:=\n")
        result = self.invoke("sig","base.rk","--only","second",status=0)
        self.assertEqual(result.stdout,"second(x):u8->u32=\n")

    def test_long_prefix(self):
        for length in (160,161):
            prefix = "q(x):u8" + " "*(length-8) + "="
            self.files(prefix+"x","q(x):u16=x")
            hint = self.error()["hint"]
            self.assertEqual(hint, "Expected "+prefix if length == 160
                             else "Use sig on the baseline for the expected declaration.")

    def test_added_missing_invalid(self):
        for base, edit, message in [
            ("q x=x", "q x=x\nr x=x", "Unexpected declaration for r."),
            ("q x=x\nr x=x", "q x=x", "Missing declaration for r."),
        ]:
            self.files(base, edit)
            error = self.error()
            self.assertEqual((error["message"],error["hint"]),(message,""))
        self.files("f(x):u7=x","f(x):u8=x")
        bad = self.invoke("check","edit.rk","--against","base.rk","--json")
        error = json.loads(bad.stderr)["error"]
        self.assertEqual((error["file"],error["code"]),("base.rk","E_WIDTH"))

    def test_batch_and_output_preserved(self):
        self.files("f(x):u8->u32=x","f(x):u8=x")
        output = self.root/"api.h"
        output.write_text("unchanged")
        jobs = [["header","edit.rk","--against","base.rk","-o","api.h"],
                ["check","base.rk","--against","base.rk"]]
        result = self.invoke("batch",stdin="".join(json.dumps(j)+"\n" for j in jobs))
        first, second = map(json.loads,result.stdout.splitlines())
        self.assertEqual(first["error"]["hint"],"Expected f(x):u8->u32=")
        self.assertTrue(second["ok"])
        self.assertEqual(output.read_text(),"unchanged")


if __name__ == "__main__":
    unittest.main()
