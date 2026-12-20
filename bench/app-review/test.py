"""Run from a trusted checkout on Linux x86-64. Does not launch the game."""
import json
import statistics
from pathlib import Path
import tempfile
import unittest

import explore as e


class Application(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = e.build(e.FILES, e.DEMO, native=True)

    def test_graph(self):
        symbols = self.report["symbols"]
        for name, expected in (("paint", {"render","tick"}), ("loadTest", {"fare","strike","mend"})):
            result = json.loads(e.run(e.RILL, "app", "context", name, *e.FILES, "--json"))
            functions = {s["name"] for s in result["dependencies"] if s["kind"] == "function"}
            self.assertEqual(functions, expected)
            self.assertEqual({k for k in symbols[name]["refs"] if symbols[k]["kind"] == "function"}, expected)
            for k in expected:
                self.assertIn(name, [user for user in symbols if k in symbols[user]["refs"]])
        for name in ("fare","strike","mend"):
            self.assertIn("one_"+name, symbols[name]["refs"])
        for row in symbols.values():
            self.assertLessEqual(row["line"], row["end"])
            self.assertLessEqual(row["end"], len(self.report["sources"][row["file"]]))

    def test_small(self):
        source = "char word[2];\npub probe():i32=missing();\n"
        rows = e.index({"a.ra":source})
        self.assertEqual(rows["word"]["unresolved"], [])
        self.assertEqual(rows["probe"]["unresolved"], ["missing"])
        report = {"symbols":rows, "sources":{"a.ra":["</script>"]}, "hashes":{}}
        page = e.render(report)
        self.assertNotIn('["</script>"]', page)

    def test_comment_separator(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path/"t.ra").write_text("// Hello\u2028World\npub f():i32=3;\n")
            report = e.build(["t.ra"],path)
            n = report["symbols"]["f"]["line"]
            self.assertEqual(report["sources"]["t.ra"][n-1], "pub f():i32=3;")

    def test_locations(self):
        data = self.report["native"]
        self.assertTrue(any(row[1] == "loadTest" for row in data["lines"]["app/api.ra:48"]))
        self.assertNotIn("app/api.ra:5", data["lines"])
        addresses = [row[0] for group in data["lines"].values() for row in group]
        self.assertEqual(len(set(addresses))+data["missing"], data["total"])
        print("Names, attributed, unknown:",len(self.report["symbols"]),len(addresses),data["missing"])
        with self.assertRaises(ValueError):
            e.match_text(b"same length",b"same lengtH")

    def test_case(self):
        self.assertFalse(e.supports_case(self.report))
        trial = json.loads((e.HERE / "trial.json").read_text())
        recorded = dict(self.report, trial=trial)
        self.assertTrue(e.supports_case(recorded))
        self.assertIn("function beginCase()",e.render(recorded))
        symbols = self.report["symbols"]
        self.assertIn("strike",symbols["duelTick"]["refs"])
        self.assertIn("one_strike",symbols["strike"]["refs"])
        for path in ["app/api.ra", "app/voyage.ra", "rules.rk"]:
            changed = dict(recorded, hashes={**recorded["hashes"], path:"modified"})
            self.assertFalse(e.supports_case(changed))
            self.assertNotIn("function beginCase()",e.render(changed))

    def test_hit(self):
        # Check the scenario with the actual generated scalar helper.
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path/"rules.rk").write_bytes((e.DEMO/"rules.rk").read_bytes())
            (path/"hit.ra").write_text("pub main():i32=one_strike(18,14,8)!=12;")
            e.run(e.RILL,"app","hit.ra","rules.rk","--emit","exe","-o","hit",cwd=path)
            e.run(path/"hit",cwd=path)

    def test_timings(self):
        trial = json.loads((e.HERE / "trial.json").read_text())
        self.assertEqual(trial["rules_sha256"],self.report["hashes"]["rules.rk"])
        self.assertEqual(trial["harness_sha256"],e.sha((e.HERE / "rules.c").read_bytes()))
        self.assertEqual(set(trial["samples"]), {"rill_fare","rill_mend","rill_strike"})
        for row in trial["samples"].values():
            self.assertEqual(set(row), {"31","4096","262144"})
            for size, data in row.items():
                self.assertEqual(len(data["ns"]), 9)
                self.assertEqual(statistics.median(data["ns"])/(int(size)*data["repeats"]),data["median"])


if __name__ == "__main__":
    unittest.main()
