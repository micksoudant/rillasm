---
name: rillasm
description: Build, test and tune RillASM (.rill) for Linux x86-64 or AArch64.
---

Use rill or `python3 -S -B <skill>/scripts/rill.py` (3.10+, GCC). Never execute .rill as Python.

For repairs start with the caller and `rill symbols . --name f`. Use the signature to order arguments. Cast widths explicitly, e.g. `gain:u32=7`. Verify with `rill test . --json` on trusted projects. For games start with [graphics](references/graphics.md). Load other references only for missing details.

- `rill check . --json` checks a rill.json project or replace . with a file.
- `rill build . -o app`, `run`, `asm`, `header`, `fmt`, `compact`.
- [Types and projects](references/contract.md) · [I/O and vectors](references/apps.md) · [Kernels and C ABI](references/language.md).

```rill
def dot(a,b): return sum(a*b)
def main():
    n=0
    for b in chunks(65536): n+=count(b,10)
    print(n)
    return 0
```

Untyped scalar parameters use u64. Untyped kernel arrays use wrapping u32. On x86 try --target dispatch for bytes or avx2 for direct kernels.
