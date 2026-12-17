---
name: rillasm
description: Write, check, tune and compile RillASM (.rill) programs and kernels to Linux x86-64 or AArch64 assembly. Use for explicit RillASM or .rill work.
---

Use `python3 <skill-directory>/scripts/rill.py` as `rill` below, or `./rill` in the project. Python 3.10+ and GCC. Never execute .rill as Python.

For a CLI app, read [the app reference](references/apps.md) first. Start with `def main():` and `return 0`. Use `for b in chunks(65536):` for raw blocks and `records(65536)` for whole-line batches. Variables are block-scoped. Cast widths explicitly. The short form for an ordinary unsigned scalar parameter is just its name.

For sibling imports, @export, @record, Span, lifetime rules or diagnostic coordinates see [the contract](references/contract.md). Use --target aarch64 on x86 with aarch64-linux-gnu-gcc and QEMU user for run.

For arithmetic kernels use the following shorthand.

```python
def dot(a, b): return sum(a * b)
def mix(out, a, b, gain: u32): store(out, a * gain + b)
```

Untyped kernel parameters are equal-length read-only u32 arrays except the disjoint store destination. Annotate scalars. Use elementwise + - * & | ^ without indices. Arithmetic wraps. See [reference](references/language.md) for programs, types and C ABI.

- `rill check f.rill --json` shows signatures or the first diagnostic on stderr.
- `rill asm f.rill -o f.s` defaults to baseline GCC. Add `--target avx2 --backend direct` to require direct lowering of every kernel. `rill header f.rill -o f.h` emits C declarations.
- For trusted u32 kernel-only files on AVX2, `rill tune f.rill --sizes 4096 --emit-best fast.s --brief` measures GCC and four direct variants. Substitute the workload length. Recheck near ties. Test the algorithm independently, since tune checks agreement with the expression.
- `rill run f.rill` executes a trusted main. Use `rill build f.rill -o app` to keep the executable.
- For programs, see [application primitives](references/apps.md). Use `--target dispatch` on x86-64 to choose wide byte operations at runtime and `--target portable` for the scalar GCC path. SDL3 is optional for graphics.
- `rill compact f.rill` produces short source for context. `rill expand f.rill` makes inferred declarations explicit. Both require single-file functions, remove comments and verify the lowered program. Keep the original file for maintenance.
