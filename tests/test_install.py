"""Exercise the optional installer without touching the invoking user's PATH."""
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                     "Linux x86-64 installer")
class Installation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Rill install ")
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.destination = self.directory / "new install"

    def install(self, root=ROOT, env=None, error=None):
        result = subprocess.run([sys.executable, "-IB", root / "tools/install.py", self.destination],
                                cwd=self.directory, capture_output=True, text=True, env=env, timeout=30)
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_move_and_run(self):
        self.install()
        moved = self.destination.rename(self.directory / "moved")
        for name in ("NOTICE", "LICENSE", "AUTHORS.md", "rillbuild.py", "rill"):
            self.assertEqual((moved / name).read_bytes(), (ROOT / name).read_bytes())
        sources = {p.name for p in (ROOT / "compiler").glob("*") if p.suffix in (".py", ".s", ".c")}
        self.assertEqual({p.name for p in (moved / "compiler").iterdir()}, sources)
        for backend in ("gcc", "direct"):
            result = subprocess.check_output([moved / "rill", "run", ROOT / "demos/count.rk",
                                              "--backend", backend], input=bytes(range(256)),
                                             cwd=self.directory, timeout=30)
            self.assertEqual(result, b"128\n")
        subprocess.run([moved / "rill", "app", ROOT / "bench/stable/caller.ra",
                        ROOT / "bench/stable/answer.ra", "--emit", "exe", "-o", "app"],
                       cwd=self.directory, check=True, timeout=30)
        subprocess.run(["./app"], cwd=self.directory, check=True, timeout=10)

    def test_c_caller_requires_generated_prototype(self):
        self.install()
        for command, output in (("header", "count.h"), ("obj", "count.o")):
            subprocess.run([self.destination / "rill", command, ROOT / "demos/count.rk",
                            "-o", output], check=True, cwd=self.directory, timeout=30)
        link = ["gcc", "-std=c11", "-Werror", "-I.", ROOT / "bench/install23/caller.c",
                "count.o", "-o", "caller"]
        subprocess.run(link, cwd=self.directory, check=True, timeout=30)
        result = subprocess.check_output(["./caller"], cwd=self.directory, timeout=10)
        self.assertEqual(result, b"counts OK\n")
        (self.directory / "count.h").write_text("#include <stdint.h>\n")
        missing = subprocess.run(link, cwd=self.directory, capture_output=True, timeout=30)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn(b"rill_main", missing.stderr)

    def test_missing_prerequisites(self):
        env = dict(os.environ, PATH=str(self.directory))
        for tool in ("python3", "gcc", "as", "ld"):
            self.install(env=env, error="Missing prerequisite on PATH: " + tool)
            self.assertFalse(self.destination.exists())
            (self.directory / tool).symlink_to(shutil.which(tool))

    def test_existing_directory_untouched(self):
        self.destination.mkdir()
        original = self.destination / "rill"
        original.write_text("keep")
        self.install(error="Destination already exists")
        self.assertEqual(original.read_text(), "keep")
        self.assertEqual(list(self.destination.iterdir()), [original])

    def test_incomplete_source_rolls_back(self):
        source = self.directory / "partial"
        (source / "tools").mkdir(parents=True)
        for name in ("tools/install.py", "rill"):
            shutil.copy(ROOT / name, source / name)
        self.install(root=source, error="rillbuild.py")
        self.assertFalse(self.destination.exists())


if __name__ == "__main__":
    unittest.main()
