"""Copy the RillASM CLI into a new, relocatable directory for Linux x86-64."""
import argparse
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
# Include only runtime files and notices, even in a prepared checkout.
COMPILER = """
app.py app_cli.py app_context.py app_reuse.py avx.py bytes_x86.py cli.py
core.py edits.py emit.py energy_avx.py extrema_x86.py sum_x86.py
stream.c stream.s sum.c sum.s
""".split()
FILES = ["rill", "rillbuild.py", "LICENSE", "NOTICE", "AUTHORS.md"]
FILES += ["compiler/" + name for name in COMPILER]


def check_host():
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise SystemExit("This installer requires Linux x86-64.")
    for tool in ("python3", "gcc", "as", "ld"):
        if not shutil.which(tool):
            raise SystemExit(f"Missing prerequisite on PATH: {tool}")
    # Check the interpreter the launcher will actually use.
    status = subprocess.run(["python3", "-ISB", "-c",
                             "import sys; sys.exit(sys.version_info < (3, 10))"])
    if status.returncode:
        raise SystemExit("The launcher needs Python 3.10+ as python3 on PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        probe = "#include <stdint.h>\n#include <stdio.h>\nint main(void) { return 0; }\n"
        status = subprocess.run(["gcc", "-std=c11", "-x", "c", "-", "-o", Path(tmp) / "probe"],
                                input=probe, text=True)
        if status.returncode:
            raise SystemExit("C11 link failed. Check GCC, binutils and libc development files.")


def install(destination):
    check_host()
    # Claim only a fresh directory. Never merge with an earlier installation.
    try:
        destination.mkdir()
    except FileExistsError:
        raise SystemExit(f"Destination already exists: {destination}") from None
    try:
        (destination / "compiler").mkdir()
        for name in FILES:
            shutil.copy(ROOT / name, destination / name)
        subprocess.run([destination / "rill", "--version"], check=True)
    except BaseException:
        shutil.rmtree(destination)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory under an existing parent")
    args = parser.parse_args()
    try:
        install(args.destination.absolute())
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Installation failed: {error}")
