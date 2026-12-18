# RillASM 2.0.0 release audit

## What we tested

The [2.x contract](../../docs/STABILITY.md) protects defined behavior on Linux x86-64. The release fixes ordered callback selection for reversed indexing without changing the grammar. We expected the same valid program to return 12 through either spelling. We also required ordinary calls, byte wrapping and an unrelated library to keep working.

Four fresh author sessions used GPT-6.3 Astra and GPT-6.2 Sol, one of each per task. They received the exact task file followed by the checkout guide, with one draft, no tools, no project history and no repairs. The call and kernel oracles were written before the respective prompts. The same submissions ran against alpha 11 (`497145b`) and 2.0.0. This isolates compiler behavior. It gives no estimate of general authoring success or cross-language agent cost.

| Brief and guide | Draft | Alpha 11 | 2.0.0 | o200k task + guide + source |
|---|---|---|---|---|
| [Callbacks](brief.txt) · [APP](../../skills/rillasm/APP.md) | [Both authors](answer.ra) | Exit 2, reversed call failed | Pass | 162 + 315 + 48 |
| [Library](kernel.txt) · [Kernel](../../skills/rillasm/SKILL.md) | [Astra](astra.rk) | Pass | Pass | 87 + 102 + 38 |
| Same library | [Sol](sol.rk) | Pass | Pass | 87 + 102 + 38 |

Both application authors gave identical source. The [caller](caller.ra) tests both ends of a two-entry callback table and all 65,536 pairs of byte values. Alpha 11 stops at the first incorrect reversed call, so its program timing cannot be compared. The [C reference](oracle.c) checks two kernels at 130 lengths and four thresholds per length, including zero, full-scale input and an output sentinel. Both library drafts also passed on emulated AArch64 in 2.0.0. The stable tests include four negative controls. The wider [ordering suite](../../tests/test_app_order.py) checks callee effects, records, computed pointers, one-past addresses, invalid literals, skipped branches, native O1/O3 and WebAssembly.

[Raw measurements](results.json) include both tokenizers, return codes, hashes, sizes and six alternating builds after warmup. Count task, guide without its final newline and exact source with its newline separately. Exclude formatting fences, feedback, hidden reasoning and metadata. No compiler calls or diagnostics were shown to authors. Both native executables were 16,056 bytes. Each library object matched its own baseline byte for byte. The two authors produced different object sizes (2,256 and 1,488 bytes) despite equal source token counts. Whole-harness timings include process launch and checks. This is a correctness experiment with no speed claim.

### Author feedback

- Astra, callbacks — The guide leaves it unclear whether reversed C indexing counts as a callback element for evaluation order.
- Sol, callbacks — The guide left me unsure whether `i[ops]` gets the same callback evaluation-order guarantee as `ops[i]`.
- Astra, library — It was unclear whether comparisons yield numeric values usable as multiplication masks.
- Sol, library — I had to infer that a comparison yields numeric 0 or 1 when used in arithmetic.

The reference now clarifies indexing. Test guide changes separately on fresh tasks before adding tokens. Keep these tasks for regression only.

## Reproduce

Run the first command in the extracted release. The other commands require the optional tools listed below.

```sh
python3 -B tests/test_stable.py -v
python3 -B -m unittest discover -s tests -v
python3 -B bench/operators/check.py
python3 -B bench/typed/check.py
taskset -c 10 python3 -B bench/stable/replay.py "$BASE/rill"
```

Set BASE to a checkout of alpha 11. Use a valid single CPU for replay. The recorded environment was Linux x86-64, Ryzen 9 7940HS, Python 3.14.10, GCC 16.2.1, AArch64 GCC 16.2.0, QEMU 11.1.4, Clang and wasm-ld 22, Node and js-tiktoken. The operator and typed suites need AVX2, the cross compiler and QEMU. Their [operator](operators.json) and [typed](typed.json) reports reproduce the original assembly, caller and oracle hashes. The generated header digests changed since the historical studies. The public C callers still pass.

For the additional emulated checks run in a temporary directory with ROOT pointing to the release.

```sh
for src in "$ROOT"/bench/stable/astra.rk "$ROOT"/bench/stable/sol.rk
do
  "$ROOT/rill" header "$src" -o api.h
  "$ROOT/rill" obj "$src" --target aarch64 -o unit.o
  aarch64-linux-gnu-gcc -static -O2 -I. "$ROOT/bench/stable/oracle.c" unit.o -o test
  qemu-aarch64-static ./test
done
```
