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
