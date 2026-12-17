# Expressive power per token

Use the repository root, an AVX2 Linux x86-64 machine, [the ARM toolchain](../../docs/PLATFORMS.md), Rust, Node and js-tiktoken 1.0.21.

```sh
python3 -B bench/lanes/probe.py
python3 -B bench/lanes/product.py
python3 -B bench/lanes/trial.py replay
node bench/lanes/count.cjs
d=$(mktemp -d)
git archive 07ec6e3 rill skills/rillasm | tar -xf - -C "$d"
python3 -B bench/lanes/compat.py "$d"
```

[Six computations](inputs.json) compare compact scalar loops, checked kernels, dense ASCII and two experimental operand conventions. The [probe](probe.py) counts complete source including final newlines. It compares exact headers and assembly of the four kernel spellings. The scalar loop is an independent control with weaker alias requirements. Compare only disjoint outputs. The [C caller](check.c) checks each distinct implementation, including tails, sentinel words, unaligned vector starts and shift distances greater than 31. Five paths cover baseline x86, host portable C, emulated Linux AArch64, GCC AVX2 and direct AVX2. Each path runs 18,576 checks of loops and 18,576 of kernels. The two AVX2 loop controls use the same GCC implementation. These counts include repetitions. The [compatibility audit](compat.json) compares exact assembly from 07ec6e3 for the same input paths, including all 11 demos. Cross SDL is excluded.

[High product](product.json) compares the original split arithmetic, the new mulhi call and a Rust u128 product with the same C ABI. Full Rust source includes the crate and ABI declarations. Compare median native chained-call time on a pinned CPU over 15 rotated rounds after one warm-up, 8 million calls each including harness overhead. Each round verifies matching final state. The independent Python oracle separately checks all three implementations and the ARM cross build. ARM uses QEMU only for correctness.

[Trial packets](trial.py) cover two creations and an ABI-preserving edit. Each author was a fresh context instructed to read its own card only and write one answer, with no compiler feedback. Shared filesystem isolation was by instruction. Use `python3 -B bench/lanes/trial.py prepare NEW_DIRECTORY` to recreate the [hashes](freeze.txt). Run score with the same directory after collecting answer.txt per author. Two authors per form. The last two packets tested grouped declarations after observing the original six results and use the same task. [Original replay](before.json) shows what the first lowering did before zero-operand simplification. [Final replay](answers.json) checks exact argument order, 37 sizes, both baseline and direct output, four thresholds, sentinels and an independent scalar oracle. The [cost proxy](cost.json) includes the complete instructions, starter and first answer once per author. It excludes general chat, reasoning and tool metadata. It describes one small exercise on a single model. Two of the three original pairs submitted identical strings. There is no independent holdout for the follow-up.

**Limits.** The shortest representation can lose its interface on editing. The grouped variant applies only to restricted signatures. No result here establishes the shortest possible encoding or fastest possible selection for every computation. The measured Rust comparison is one primitive.

After the JPEG optimization, the compatibility run reads the original [frozen decoder](../jpeg/baseline.rill) for its gray entry. The [new application evidence](../jpeg/README.md) checks the changed source separately.

The archived [original Skylark](../sky/baseline.rill) also remains the compatibility input after the [renderer changes](../sky/README.md).

Both weather inputs remain pinned to their [original](../stations/baseline.rill) and [record migration](../stations/records.rill) versions. [Station aggregation](../stations/README.md) checks the new applications.
