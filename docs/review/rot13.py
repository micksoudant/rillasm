"""Generate one offline, checked design example from the trusted ROT13 demo."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEMO = ROOT / "demos" / "rot13.rk"
RILL = ROOT / "rill"
SOURCE = b":=x-65&223<13?x+13:x-65&223<26?x-13:x\n"


def explain(byte):
    """Trace the two source decisions. The emitted code can use SIMD masks."""
    offset = (byte - 65) % 256
    position = offset & 223
    if position < 13:
        action, result = "add", byte + 13
    elif position < 26:
        action, result = "subtract", byte - 13
    else:
        action, result = "keep", byte
    return dict(offset=offset, position=position, action=action, result=result)


def report():
    if DEMO.read_bytes() != SOURCE:
        raise ValueError("This illustrated example is specific to the original rot13.rk.")
    rows = [explain(x) for x in range(256)]
    expected = bytes.maketrans(
        b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
        b"NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm",
    )
    if bytes(row["result"] for row in rows) != expected:
        raise ValueError("The explanation disagrees with the alphabet table.")

    with tempfile.TemporaryDirectory() as directory:
        binary = Path(directory) / "rot13"
        subprocess.run([RILL, "build", DEMO, "--target", "x86-64", "-o", binary],
                       check=True, timeout=30)
        for data in (b"", bytes(range(256)), bytes(range(256))*256+b"Ab!"):
            actual = subprocess.check_output([binary], input=data, timeout=10)
            if actual != data.translate(expected):
                raise ValueError("The native executable disagrees with the alphabet table.")

    assembly = subprocess.check_output([RILL, "asm", DEMO, "--target", "x86-64"],
                                       timeout=30, text=True)
    version = subprocess.check_output([RILL, "--version"], text=True).strip()
    template = (HERE / "rot13.html.in").read_text(encoding="utf-8")
    return (template.replace("@SOURCE@", escape(SOURCE.decode().strip()))
            .replace("@VERSION@", escape(version))
            .replace("@DIGEST@", sha256(SOURCE).hexdigest())
            .replace("@ROWS@", json.dumps(rows, separators=(",", ":")))
            .replace("@ASSEMBLY@", escape(assembly)))


if __name__ == "__main__":
    sys.stdout.buffer.write(report().encode("utf-8"))
