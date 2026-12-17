"""Compare constrained leaf code outside Linux. Start in the repository root."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

here = Path(__file__).resolve().parent
rill = here.parents[1] / "rill"
source = here / "first.rill"


def out(*cmd):
    return sp.check_output(cmd, text=True)


def check(d, arm):
    target = "aarch64" if arm else "x86-64"
    prefix = "aarch64-linux-gnu-" if arm else ""
    cc = prefix + "gcc"
    flags = ["-O2", "-ffreestanding", "-mgeneral-regs-only", "-ffunction-sections",
             "-fno-stack-protector", "-fno-asynchronous-unwind-tables",
             "-march=" + ("armv8-a" if arm else "x86-64")]
    if not arm:
        flags.append("-mno-red-zone")
    simd = r"\b(?:[vqdsbh]\d+|[xyz]mm\d+)\b" if arm else r"\b[xyz]mm\d+\b"
    default = out(rill, "asm", source, "--target", target)
    (d / "lowered.c").write_text(out(rill, "c", source, "--target", target))
    info = dict(gcc=out(cc, "-dumpfullversion").strip(), flags=flags,
                default_vector_registers=sorted(set(re.findall(simd, default))))
    (d / "weight.c").write_text(out(rill, "c", here / "weight.rill", "--target", target))
    out(cc, *flags, "-c", d / "weight.c", "-o", d / "weight.o")
    info["weight_undefined"] = out(prefix + "nm", "-u", d / "weight.o").splitlines()
    sections = []
    for name in ("control", "entry"):
        obj = d / (name + ".o")
        out(cc, *flags, "-I", d, "-c", here / (name + ".c"), "-o", obj)
        undefined = out(prefix + "nm", "-u", obj).strip()
        asm = out(cc, *flags, "-I", d, "-S", here / (name + ".c"), "-o", "-")
        if undefined or re.search(simd, asm):
            raise ValueError((name, undefined, "check object and registers"))
        if re.search(r"^\s*[0-9a-f]+\s+R_", out(prefix + "objdump", "-r", "-j", ".text.scan", obj), re.M):
            raise ValueError("scan has relocations")
        out(prefix + "objcopy", "-O", "binary", "-j", ".text.scan", obj, d / "raw")
        sections.append((d / "raw").read_bytes())
        out(cc, "-O2", "-static", here / "check.c", obj, *([d / "raw.o"] if name == "control" else []),
            "-o", d / "test")
        runner = [shutil.which("qemu-aarch64-static") or "qemu-aarch64"] if arm else []
        info[name + "_cases"] = int(out(*runner, d / "test"))
        if info[name + "_cases"] != 81930:
            raise ValueError("incomplete oracle run")
    if not sections[0] or sections[0] != sections[1]:
        raise ValueError("inspect differences in generated machine code")
    info.update(scan_bytes=len(sections[0]), sha256=hashlib.sha256(sections[0]).hexdigest())
    return info


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    results = {}
    for arm in (False, True):
        arch = "aarch64" if arm else "x86-64"
        (d / "raw.s").write_text(out(rill, "asm", source, "--target", arch))
        out("aarch64-linux-gnu-gcc" if arm else "gcc", "-c", d / "raw.s", "-o", d / "raw.o")
        results[arch] = check(d, arm)
    print(json.dumps(results, indent=2))
