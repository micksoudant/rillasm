# Compact kernel operator coverage

Does the [experimental grammar](../../agent/KERNEL.md) preserve the meaning and native output of the shared u32 operations in RillASM 1.1? The [generator](check.py) enumerates a bounded set of expression trees, then renders each twice. The ordinary declaration uses explicitly grouped expressions. The compact declaration tests precedence by omitting unnecessary binary parentheses. Each kernel takes inputs in the order y, k, x, with scalar k between the two arrays.

| Construction | Expressions |
|---|---:|
| Each ordered pair of 14 binary operators, inner operation on the left or right | 392 |
| All six unsigned comparisons as select conditions | 6 |
| Each binary operator in either select branch, in either operand of its comparison or surrounding a select on either side | 84 |
| Nested select in either branch without extra parentheses | 2 |
| Total | 484 |

The binary pairs include all 160 valid ungrouped three-input combinations. For the other 36 combinations, two adjacent comparisons require parentheses. Both groupings are tested and every ungrouped comparison chain must be rejected.

Each expression becomes both a map and a wrapping sum. **All 968 kernels matched** on expression trees, generated header and exact assembly bytes within each route. The [C caller](caller.c) exercised one shared binary per route. Each call uses one of 19 scalar inputs and 18 lengths, including zero, vector tails and unroll boundaries. The [recorded run](result.json) passed **331,056 calls per route**, or **993,168 total**, on baseline x86-64 GCC, direct AVX2 with unroll 4 and Linux AArch64 GCC under QEMU.

Python computes all expected lane values and prefix sums directly from the enumerated trees using unsigned modular arithmetic, independent of both parsers and code generators. Inputs include equality, reversed edge pairs, high-bit values, shift distances around 32 and seeded random lanes. The caller uses offset arrays, initializes output lanes to the complement of the expected result and checks adjacent guards. Each route must consume its entire oracle stream.

This tests the listed compositions. It cannot establish arbitrary nesting, every input value, all calling conventions, other numeric types or general language completeness. These are generated fixtures with no authoring or speed measurements.

## Reproduce

Run from the repository root on x86-64 Linux with AVX2, Python, GCC, an AArch64 cross compiler with static libraries, QEMU and a writable executable temporary directory. The archive used Python 3.14.10, GCC 16.2.1, cross GCC 16.2.0 and QEMU 11.1.4.

```sh
d=$(mktemp -d)
python3 -B bench/basics/check.py > "$d/result.json"
cmp "$d/result.json" bench/basics/result.json
```

Compiler versions can change assembly digests. Equality between spellings is always checked within a run. A native failure gives the zero-based expression index, scalar, length and, for individual map mismatches, the lane. From this directory use `python3 -B -c 'import check; print(list(check.cases())[0])'` with that index to inspect the expression and oracle tree.

## Related checks

- [Typed declarations](typed/README.md) exercise named arguments and six element types with an independent caller.
- [Teaching study](../teaching/README.md) measures the earlier matched u32 skills. [Mixed skill check](skill/README.md) exercises the shorter combined guide separately.
- [Initial](startup-before.json) and [tuned](startup.json) motion replays use the same [driver](../compact/demo.py), CPU 6, two shuffled series of 11 fresh CLI processes per route and form. On direct AVX2 the initial typed frontend took 38.05 / 38.51 ms versus 35.17 / 35.34 ms for 1.1. Import timing identified the general CLI module on the compact path. Load its file protection and diagnostics only where used. With assembly to stdout the tuned medians were 35.71 / 35.88 ms versus 34.81 / 35.07 ms for direct and 66.67 / 66.97 ms versus 65.94 / 65.73 ms for GCC x86-64. The archives include raw samples, dispersion and shared per-route runtimes. This is a startup comparison with warm filesystem caches. A command writing a named file still imports the protection helper.
