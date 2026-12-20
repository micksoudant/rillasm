"""Replay a trusted source tree in a fresh directory on Linux x86-64."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tarfile
import tempfile
import time

HERE = Path(__file__).resolve().parent


def run(cmd, *, data=b"", expect=None, error=None, **options):
    start = time.perf_counter_ns()
    result = subprocess.run(cmd.split(), input=data, capture_output=True, timeout=60, **options)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    print(f"{elapsed:9.3f} ms  exit {result.returncode}  {cmd}")
    if result.stdout:
        print(result.stdout.decode().rstrip())
    if result.stderr:
        print(result.stderr.decode().rstrip())
    if error is not None:
        if result.returncode <= 0 or error not in result.stderr:
            raise SystemExit("Expected failure missing")
    else:
        result.check_returncode()
    if expect is not None and result.stdout != expect:
        raise SystemExit("Unexpected output")
    return result.stdout


def cross_build(sysroot):
    compiler = shutil.which("aarch64-linux-gnu-gcc")
    emulator = shutil.which("qemu-aarch64-static") or shutil.which("qemu-aarch64")
    if not compiler or not emulator:
        raise SystemExit("Need aarch64-linux-gnu-gcc and qemu-aarch64[-static]")
    for tool in (compiler, emulator):
        print(subprocess.check_output([tool, "--version"]).decode().splitlines()[0])
    Path("sysroot").symlink_to(sysroot, target_is_directory=True)
    run("rill build count.rk --target aarch64 -o arm-count")
    run("rill obj count.rk --target aarch64 -o arm-count.o")
    run("aarch64-linux-gnu-gcc -std=c11 -Werror caller.c arm-count.o -o arm-caller")
    for name in ("arm-count", "arm-count.o", "arm-caller"):
        header = Path(name).read_bytes()[:20]
        if header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\xb7\x00":
            raise SystemExit(f"Expected AArch64 ELF64: {name}")
    runner = Path(emulator).name + " -L sysroot "
    run(runner + "./arm-count", data=bytes([0, 127, 128, 255]), expect=b"2\n")
    run(runner + "./arm-caller", expect=b"counts OK\n")


def smoke(archive, directory, install, sysroot):
    original_path = os.environ["PATH"]
    os.chdir(directory)
    os.environ.clear()
    os.environ.update(PATH="/usr/bin:/bin", LC_ALL="C", HOME=directory, TMPDIR=directory)
    print(platform.freedesktop_os_release()["PRETTY_NAME"], platform.release(), platform.machine())
    print(next(line.split(":")[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name")))
    for tool in ("tar", "python3", "gcc", "as", "ld", "ldd"):
        print(subprocess.check_output([tool, "--version"]).decode().splitlines()[0])
    Path("source").mkdir()
    shutil.copyfile(archive, "source.tar")
    shutil.copyfile(HERE / "caller.c", "caller.c")
    with tarfile.open("source.tar") as source:
        print("Source", source.pax_headers.get("comment", "staged tree"))
    run("tar -xf source.tar -C source")
    shutil.copyfile("source/demos/count.rk", "count.rk")
    package = Path("source")
    if install:
        installer = Path("source/tools/install.py")
        print("Installer SHA-256", hashlib.sha256(installer.read_bytes()).hexdigest())
        run("python3 -IB source/tools/install.py package")
        package = Path("package").rename("moved")
        shutil.rmtree("source")
    os.environ["PATH"] = str(package.resolve()) + ":" + os.environ["PATH"]
    if shutil.which("rill") != str(package.resolve() / "rill"):
        raise SystemExit("Wrong launcher on PATH")
    run("rill --version")
    check = run("rill check count.rk --json")
    if json.loads(check)["ok"] is not True:
        raise SystemExit("Check failed")
    run("rill build count.rk -o count")
    run("./count", data=bytes([0, 127, 128, 255]), expect=b"2\n")
    run("rill header count.rk -o count.h")
    run("rill obj count.rk -o count.o")
    run("gcc -std=c11 -Werror caller.c count.o -o caller")
    run("./caller", expect=b"counts OK\n")
    Path("limited").mkdir()
    Path("limited/python3").symlink_to("/usr/bin/python3")
    limited = dict(os.environ, PATH=str(Path("limited").resolve()))
    run(f"{package}/rill obj count.rk --backend gcc -o absent.o", env=limited,
        error=b"E_TOOLCHAIN Cannot run gcc")
    if Path("absent.o").exists():
        raise SystemExit("Unexpected output after failure")
    if sysroot:
        os.environ["PATH"] += ":" + original_path
        cross_build(sysroot)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--install", action="store_true", help="test the optional installer")
    parser.add_argument("--arm-sysroot", type=Path, help="also cross-build and run via QEMU")
    args = parser.parse_args()
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        parser.error("this replay requires Linux x86-64")
    sysroot = args.arm_sysroot.resolve(strict=True) if args.arm_sysroot else None
    with tempfile.TemporaryDirectory(prefix="Rill install ") as directory:
        smoke(args.archive.resolve(), directory, args.install, sysroot)
