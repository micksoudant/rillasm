---
name: rillasm
description: Write, check, build, test and tune RillASM (.rill) programs and kernels for Linux x86-64 or AArch64.
---

Run `python3 <skill>/scripts/rill.py` as `rill` (Python 3.10+, GCC). Never execute .rill as Python.

- `rill symbols . --name f` finds a signature even if a body is broken. Omit --name to list all. Use a project directory with rill.json or a .rill file.
- `rill check . --json` returns the ABI or first diagnostic on stderr. `rill fmt f.rill` preserves comments. `compact` removes them for single-file functions.
- Trusted code only. `rill test . --json` builds once and checks manifest cases. `rill build . -o app` or `rill run f.rill`.
- [Project, types and diagnostics](references/contract.md) · [I/O, buffers, graphics](references/apps.md) · [Kernels and C ABI](references/language.md).

```rill
def dot(a,b): return sum(a*b)
def main():
    n=0
    for b in chunks(65536): n+=count(b,10)
    print(n)
    return 0
```

Untyped scalar parameters default to u64. Untyped kernel arrays use wrapping u32. Cast widths explicitly. Use `asm` or `header` with -o. On x86 try --target dispatch for bytes, --target avx2 for direct kernels. For ARM cross builds use --target aarch64 with aarch64-linux-gnu-gcc and QEMU user for run.
