# RillASM alpha 11 and Rust on Linux x86-64

[RillASM 2.0.0-alpha.11](https://github.com/micksoudant/rillasm/tree/497145b9e3c083a0791bd9f7b6019eafa52d16f4) · rustc 1.100.1 (20ddd0171 2026-11-25) (Arch Linux rust 1:1.100.1-1) · AMD Ryzen 9 7940HS w/ Radeon 780M Graphics · logical CPU 10

Times are medians ± median absolute deviation. Lower times are better. The ratio divides Rust time by RillASM time, so values above 1 favor RillASM. Small differences can be noise. The runs share a single host with variable load.

The [first full run](first/results.md) on CPU 6 showed large swings, especially on arrays. A follow-up one-second sample showed CPU 6 fully occupied after the test. The complete suite was repeated on CPU 10, which had been about 6% busy in the same sample. Only the selected core and the untimed Python reference calculation changed. The repeated run is shown below.

## Standalone byte streams

Whole program time in milliseconds, including launch and I/O on tmpfs, for 64 MiB + 37 bytes. Each pairing uses 12 timed runs after warmup and six fresh builds per implementation after warmup. Each program passed boundary tests and each timed output matched a Python reference. Rust uses optimized single-unit compilation, stripped symbols and abort on panic. Count and energy use explicit Rust SIMD. The two distance rows share one RillASM measurement. The last row uses AVX2 and Rust x86-64-v3. The other rows target baseline x86-64.

| Workload | RillASM ms | Rust ms | Ratio | RillASM build ms | Rust build ms | Bytes RillASM / Rust |
|:---|---:|---:|---:|---:|---:|---:|
| distance | 14.136 ± 0.903 | 36.981 ± 2.122 | 2.616 | 35.738 ± 0.853 | 131.393 ± 1.477 | 4,888 / 353,304 |
| distance SSE2 Rust | 14.136 ± 0.903 | 15.270 ± 0.790 | 1.08 | 35.738 ± 0.853 | 144.932 ± 0.253 | 4,888 / 353,304 |
| rot13 | 41.335 ± 0.783 | 37.751 ± 1.249 | 0.913 | 37.465 ± 0.679 | 126.263 ± 1.205 | 4,888 / 345,112 |
| posterize | 38.906 ± 1.027 | 41.144 ± 0.747 | 1.058 | 38.206 ± 1.263 | 128.885 ± 3.201 | 4,888 / 345,112 |
| count | 13.760 ± 0.314 | 14.290 ± 0.519 | 1.039 | 37.489 ± 0.754 | 157.357 ± 2.550 | 4,888 / 353,304 |
| energy | 13.739 ± 0.323 | 14.660 ± 0.433 | 1.067 | 39.626 ± 2.244 | 162.278 ± 7.632 | 4,888 / 353,304 |
| energy_avx | 12.761 ± 0.137 | 14.049 ± 0.414 | 1.101 | 36.468 ± 0.786 | 165.844 ± 4.490 | 4,888 / 353,304 |

## Native functions

Both languages link to the same C caller. Timings cover 20 in-process batches after warmup. Each row is a different batch, defined in bench/alpha11/native.c. Build times cover six fresh object builds, excluding the common link. The RillASM source comes from the first guide E Astra drafts in bench/alpha11/trials.json. The Rust equivalents were written for this test. Each passed the stated number of reference checks and the timed checksums agreed.

| Workload | RillASM ms | Rust ms | Ratio | RillASM build ms | Rust build ms | Checks each |
|:---|---:|---:|---:|---:|---:|---:|
| queue | 2.849 ± 0.057 | 3.203 ± 0.033 | 1.124 | 73.388 ± 2.160 | 48.580 ± 1.059 | 3648 |
| energy | 0.722 ± 0.006 | 1.880 ± 0.029 | 2.604 | 78.359 ± 6.212 | 56.093 ± 4.171 | 420 |
| span | 1.682 ± 0.009 | 1.030 ± 0.007 | 0.612 | 63.222 ± 1.998 | 41.140 ± 1.699 | 210 |
| product | 1.863 ± 0.021 | 1.837 ± 0.010 | 0.986 | 59.047 ± 2.796 | 33.411 ± 1.202 | 131200 |
| flags | 1.402 ± 0.010 | 1.403 ± 0.011 | 1.001 | 59.957 ± 2.765 | 32.068 ± 0.446 | 2062 |

## Array functions

Time per call in nanoseconds. The common bench/peers/arrays/bench.c harness checks boundary cases and output arrays. Six launches per language and target alternate in order, with one warmup and seven timed batches per size and launch. The 42 samples per cell are grouped within those launches. AVX2 and Rust x86-64-v3 enable somewhat different feature sets.

| Target, function, length | RillASM ns | Rust ns | Ratio |
|:---|---:|---:|---:|
| x86-64-dot-4096 | 571.870 ± 8.101 | 555.667 ± 14.424 | 0.972 |
| x86-64-clip-4096 | 461.700 ± 7.647 | 391.435 ± 9.241 | 0.848 |
| x86-64-gain-4096 | 120.693 ± 4.360 | 117.658 ± 4.179 | 0.975 |
| x86-64-dot-1048579 | 193,935.367 ± 15,205.400 | 179,742.167 ± 16,666.767 | 0.927 |
| x86-64-clip-1048579 | 154,325.033 ± 14,433.600 | 143,336.800 ± 18,806.433 | 0.929 |
| x86-64-gain-1048579 | 56,053.067 ± 4,919.533 | 50,902.800 ± 2,348.400 | 0.908 |
| avx2-dot-4096 | 120.927 ± 1.203 | 119.857 ± 2.095 | 0.991 |
| avx2-clip-4096 | 123.853 ± 7.006 | 125.745 ± 2.234 | 1.015 |
| avx2-gain-4096 | 57.078 ± 0.313 | 55.450 ± 0.373 | 0.971 |
| avx2-dot-1048579 | 115,053.333 ± 12,787.267 | 115,473.767 ± 12,204.867 | 1.004 |
| avx2-clip-1048579 | 109,156.967 ± 11,484.133 | 105,219.900 ± 10,182.367 | 0.964 |
| avx2-gain-1048579 | 48,493.967 ± 2,840.333 | 48,369.733 ± 3,282.433 | 0.997 |

## Source size

Complete submitted files including whitespace, any comments and Rust I/O or C interface code. RillASM supplies a stream driver and kernel loops. These figures exclude prompts, guides, retries and tools. The selections measure these implementations only. They do not measure total agent cost or author success.

| Source | RillASM o200k | Rust o200k | RillASM cl100k | Rust cl100k |
|:---|---:|---:|---:|---:|
| Two filters | 33 | 359 | 33 | 356 |
| Distance, iterator | 13 | 142 | 13 | 140 |
| Distance, SSE2 | 13 | 292 | 13 | 291 |
| Three array functions | 29 | 249 | 29 | 245 |
| Five native units | 384 | 673 | 383 | 683 |

## Reproduction

Check out `497145b9e3c083a0791bd9f7b6019eafa52d16f4` and run the following from the repository root. Set D to the extracted comparison folder. Use a valid single CPU ID in place of 10 if needed. Python 3.14.10, GCC 16.2.1, GNU ld.bfd, rustc 1.100.1 (20ddd0171 2026-11-25) (Arch Linux rust 1:1.100.1-1), Node and js-tiktoken are required. The CPU must support x86-64-v3. Use a fresh copy of the folder to keep the original measurements.

```sh
taskset -c 10 python3 -B "$D/compare.py" > "$D/results.json"
taskset -c 10 python3 -B "$D/units.py" > "$D/units.json"
python3 -B "$D/summarize.py" > "$D/results.md"
```

The two JSON result files include full stream and unit source, timings and checks. The checkout supplies the array sources and common harnesses. These are small workloads. No full application, incremental build, memory safety or blind cross-language authoring test was performed.
