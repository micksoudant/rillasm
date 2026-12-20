"""Reproduce the offline ROT13 design example without touching the checkout."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReviewExample(unittest.TestCase):
    def test_identical_checked_reports(self):
        command = [sys.executable, "-B", ROOT/"docs/review/rot13.py"]
        first = subprocess.check_output(command, timeout=60)
        second = subprocess.check_output(command, timeout=60)
        self.assertEqual(first, second)
        self.assertIn(b"rill_main:", first)
        self.assertIn(b"Decisions", first)
        for marker in (b"@SOURCE@", b"@ASSEMBLY@", b"@VERSION@", b"@ROWS@", b"@DIGEST@"):
            self.assertNotIn(marker, first)
