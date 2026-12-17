#!/usr/bin/env python3
"""Compare RillASM routes with a separate optimized C translation unit."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"skills/rillasm/scripts"))
from language import parse
from tune import measure

report = measure(parse((root/"examples/kernels.rill").read_text()),
                 "31,4096,262144", (root/"bench/baseline.c").read_text(),
                 ("checksum", (root/"bench/factored.c").read_text()))
print(json.dumps(report, indent=2))
