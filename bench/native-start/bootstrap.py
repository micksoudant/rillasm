"""Build the experimental compiler, embedding one generic Linux executable."""
import argparse
from pathlib import Path
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent


def bootstrap(output, vbmi=False):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        obj = folder/"stream.o"
        exe = folder/"stream"
        flags = ["--defsym", "VBMI=1"] if vbmi else []
        sp.run(["as", "--64", *flags, "-o", obj, HERE/"lookup.s",
                HERE.parents[1]/"compiler/stream.s"], check=True)
        sp.run(["ld", "-static", "-pie", "--no-dynamic-linker", "-z", "noexecstack",
                "-z", "noseparate-code", "-s", obj, "-o", exe], check=True)
        image = exe.read_bytes()
        marker = bytes(range(256))
        if image.count(marker) != 1:
            raise RuntimeError("expected one lookup table")
        (folder/"image.h").write_text(
            f"#define OFFSET {image.index(marker)}\n"
            "static unsigned char image[] = {" + ",".join(map(str, image)) + "};\n")
        sp.run(["gcc", "-O2", "-std=c11", "-Wall", "-Wextra", "-Werror",
                "-I", folder, HERE/"native.c", "-o", output], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    parser.add_argument("--vbmi", action="store_true", help="programs require AVX-512 BW and VBMI")
    args = parser.parse_args()
    bootstrap(args.output, args.vbmi)
