"""Check an independently written inclusive counter against the selected checkout."""
import argparse
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = bytes((0, 127, 128, 255))


def check(launcher, source):
    print(subprocess.check_output([launcher, "--version"], text=True, timeout=10).strip())
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "counter"
        subprocess.run([launcher, "build", source, "-o", exe], check=True, timeout=30)
        for label, data in (("sample", SAMPLE), ("126", b"\x7e"), ("127", b"\x7f"),
                            ("empty", b""), ("all bytes", bytes(range(256))),
                            ("tail", bytes(range(256))*256+b"\x7f")):
            expected = f"{sum(x >= 127 for x in data)}\n".encode()
            actual = subprocess.check_output([exe], input=data, timeout=10)
            if actual != expected:
                raise SystemExit(f"{label} expected {expected!r}, got {actual[:48]!r}")
            print(label, actual.decode().strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test a trusted .rk solution. Executes native code.")
    parser.add_argument("source", type=Path)
    parser.add_argument("--rill", type=Path, default=ROOT/"rill")
    args = parser.parse_args()
    check(args.rill.absolute(), args.source)
