# Opt-in AVX2 byte energy

The same [five-token source](../../../demos/energy.rk) uses SSE2 by default. `./rill build demos/energy.rk --target avx2 -o energy` selects [AVX2](../../../compiler/energy_avx.py). Run that binary only on a compatible CPU. With the default `--unroll 4`, two 32-byte loads feed four independent accumulators. The mask and shift separate even and odd bytes into nonnegative 16-bit words. `vpmaddwd` adds pairs of squares, preserving the [65,536-byte overflow bound](../README.md). Vector tails read exactly 32, 16, 8 or 4 bytes, with individual bytes for the remainder. `vzeroupper` runs after any use of YMM registers.

## Matched trials

[First](result.json) and [repeat](repeat.json) give median ± median absolute deviation from Linux x86-64 on CPU 4 of a Ryzen 9 7940HS, with GCC 16.2.1, GNU ld 2.47, rustc 1.100.1 and Python 3.14.10. [The runner](run.py) pins both RillASM targets to [8b00b07](https://github.com/micksoudant/rillasm/commit/8b00b076d0808e20e579476e3b714f755b3a3c71) with only `sum_x86.py`, `energy_avx.py` and `emit.py` overlaid. This excludes concurrent launcher changes. The SSE2 assembly matches the prior trial. All generated kernels from the overlay must match the checkout.

| Kernel ns/call | SSE2 | AVX2 | GCC `-O3 -mavx2` | SSE2 / AVX2 |
|---|---:|---:|---:|---:|
| 31 B | 2.49 ± 0.01 | 2.90 ± 0.01 | 5.01 ± 0.02 | 0.86× |
| Repeat | 2.60 ± 0.02 | 2.82 ± 0.03 | 5.24 ± 0.02 | 0.92× |
| 4 KiB | 82.84 ± 0.85 | 42.96 ± 0.60 | 311.34 ± 0.99 | 1.93× |
| Repeat | 84.34 ± 1.18 | 43.53 ± 0.66 | 318.47 ± 3.14 | 1.94× |
| 64 KiB | 1,297.51 ± 6.65 | 708.94 ± 3.11 | 4,972.36 ± 7.18 | 1.83× |
| Repeat | 1,342.44 ± 12.37 | 731.66 ± 6.54 | 5,146.75 ± 48.74 | 1.83× |
| 8 MiB + 37 B | 171,812 ± 6,302 | 99,792.5 ± 3,497 | 643,545 ± 4,704 | 1.72× |
| Repeat | 175,163 ± 4,854 | 123,872 ± 8,591 | 658,413 ± 5,905.5 | 1.41× |

The [C caller](../caller.c) rotates eight implementations through 24 measured batches after warmup. At 64 KiB, separate widening loads took 817 and 850 ns, unpacking took 713 and 744 ns, and the mask took 709 and 732 ns. One, two, four and eight groups of 16 bytes are selectable via `--unroll`. The JSON names `avx1`, `avx2`, `avx4` and `avx8` refer to these group counts on the AVX2 target. Eight groups shaved under 1% at 64 KiB but took 699 text bytes and lost on 257 B and 4 KiB. Four groups use 498 text bytes against 446 for SSE2 and 864 for GCC. Tiny calls can regress, especially at 31 bytes. Larger buffers showed run-to-run variation.

| Complete program ms | SSE2 | AVX2 | GCC AVX2 | [Rust AVX2](avx.rs) |
|---|---:|---:|---:|---:|
| Build | 33.087 ± 0.438 | 33.264 ± 0.500 | 81.997 ± 0.989 | 122.771 ± 0.938 |
| Repeat | 36.593 ± 0.945 | 36.578 ± 0.549 | 86.978 ± 2.108 | 135.288 ± 2.114 |
| 8 MiB + 37 B | 0.768 ± 0.047 | 0.666 ± 0.037 | 1.565 ± 0.037 | 1.152 ± 0.042 |
| Repeat | 0.809 ± 0.036 | 0.761 ± 0.023 | 1.667 ± 0.082 | 1.191 ± 0.037 |
| 64 MiB + 37 B | 5.681 ± 0.061 | 5.043 ± 0.122 | 10.099 ± 0.178 | 5.558 ± 0.177 |
| Repeat | 6.219 ± 0.350 | 5.198 ± 0.087 | 10.140 ± 0.171 | 5.722 ± 0.167 |

Build medians for both direct targets were within the measured spread. On the largest file, AVX2 was 1.13–1.20× as fast as SSE2 and 1.10× as fast as Rust using the same four-accumulator AVX2 algorithm. Both direct binaries were 4,888 bytes versus 16,296 for GCC and 353,304 for Rust. The Rust source measured 476 o200k_base and 475 cl100k_base tokens, including I/O. RillASM provides a fixed driver. Driver and library costs differ. These trials measure one complete program and machine.

The [same protocol](../README.md) applies with nine fresh builds and 15 launches after warmup per size. Seeds 6201 and 6202 shuffle ordering. All four programs use the same seeded files, checked after each run. Rust adds `-C target-feature=+avx2` to the [existing flags](../../peers/compare.py). The shared toolchain probe records Go's version. This comparison has no new Go variant. [Guard-page tests](../../../tests/test_energy.py) cover all four AVX2 unroll factors and SSE2 at both buffer edges, across tails and multi-block inputs.

## Reproduce

Use the [parent prerequisites](../README.md) and an AVX2 CPU. Verification compares input hashes and answers with the independently verified SSE2 report. These commands leave the recorded JSON intact.

```sh
python3 -B -m unittest discover -s tests -p test_energy.py -v
python3 -B bench/energy/verify.py
python3 -B bench/energy/avx/check.py
taskset -c 4 python3 -B bench/energy/avx/run.py 6201
taskset -c 4 python3 -B bench/energy/avx/run.py 6202
```
