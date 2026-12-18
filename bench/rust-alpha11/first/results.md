# RillASM alpha 11 and Rust on Linux x86-64

[RillASM 2.0.0-alpha.11](https://github.com/micksoudant/rillasm/tree/497145b9e3c083a0791bd9f7b6019eafa52d16f4) · rustc 1.100.1 (20ddd0171 2026-11-25) (Arch Linux rust 1:1.100.1-1) · AMD Ryzen 9 7940HS w/ Radeon 780M Graphics · logical CPU 6

Times are medians ± median absolute deviation. Lower times are better. The ratio divides Rust time by RillASM time, so values above 1 favor RillASM. Small differences can be noise. The runs share a single host with variable load.

## Standalone byte streams

Whole program time in milliseconds, including launch and I/O on tmpfs, for 64 MiB + 37 bytes. Each pairing uses 12 timed runs after warmup and six fresh builds per implementation after warmup. Each program passed boundary tests and each timed output matched a Python reference. Rust uses optimized single-unit compilation, stripped symbols and abort on panic. Count and energy use explicit Rust SIMD. The two distance rows share one RillASM measurement. The last row uses AVX2 and Rust x86-64-v3. The other rows target baseline x86-64.

| Workload | RillASM ms | Rust ms | Ratio | RillASM build ms | Rust build ms | Bytes RillASM / Rust |
|:---|---:|---:|---:|---:|---:|---:|
| distance | 15.486 ± 0.542 | 44.838 ± 0.434 | 2.895 | 45.596 ± 0.807 | 179.676 ± 13.215 | 4,888 / 353,304 |
| distance SSE2 Rust | 15.486 ± 0.542 | 16.142 ± 0.522 | 1.042 | 45.596 ± 0.807 | 196.272 ± 7.016 | 4,888 / 353,304 |
| rot13 | 41.877 ± 2.865 | 43.980 ± 4.306 | 1.05 | 47.067 ± 5.331 | 190.645 ± 43.253 | 4,888 / 345,112 |
| posterize | 37.740 ± 2.122 | 41.292 ± 1.840 | 1.094 | 49.428 ± 6.905 | 176.448 ± 9.683 | 4,888 / 345,112 |
| count | 10.770 ± 0.272 | 11.358 ± 0.699 | 1.055 | 40.101 ± 1.720 | 166.556 ± 1.951 | 4,888 / 353,304 |
| energy | 10.999 ± 0.406 | 11.448 ± 0.383 | 1.041 | 30.686 ± 0.548 | 126.730 ± 0.978 | 4,888 / 353,304 |
| energy_avx | 10.604 ± 0.260 | 11.578 ± 0.345 | 1.092 | 30.544 ± 0.452 | 132.378 ± 0.953 | 4,888 / 353,304 |

## Native functions

Both languages link to the same C caller. Timings cover 20 in-process batches after warmup. Each row is a different batch, defined in bench/alpha11/native.c. Build times cover six fresh object builds, excluding the common link. The RillASM source comes from the first guide E Astra drafts in bench/alpha11/trials.json. The Rust equivalents were written for this test. Each passed the stated number of reference checks and the timed checksums agreed.

| Workload | RillASM ms | Rust ms | Ratio | RillASM build ms | Rust build ms | Checks each |
|:---|---:|---:|---:|---:|---:|---:|
| queue | 2.834 ± 0.056 | 3.168 ± 0.034 | 1.118 | 71.986 ± 4.872 | 43.265 ± 1.791 | 3648 |
| energy | 0.713 ± 0.006 | 1.831 ± 0.005 | 2.568 | 78.742 ± 5.693 | 54.170 ± 3.875 | 420 |
| span | 1.671 ± 0.005 | 1.018 ± 0.005 | 0.609 | 62.360 ± 2.487 | 40.077 ± 0.676 | 210 |
| product | 1.828 ± 0.012 | 1.836 ± 0.012 | 1.005 | 60.255 ± 2.890 | 34.409 ± 1.244 | 131200 |
| flags | 1.389 ± 0.004 | 1.391 ± 0.010 | 1.001 | 59.480 ± 1.578 | 33.924 ± 1.112 | 2062 |

## Array functions

Time per call in nanoseconds. The common bench/peers/arrays/bench.c harness checks boundary cases and output arrays. Six launches per language and target alternate in order, with one warmup and seven timed batches per size and launch. The 42 samples per cell are grouped within those launches. AVX2 and Rust x86-64-v3 enable somewhat different feature sets.

| Target, function, length | RillASM ns | Rust ns | Ratio |
|:---|---:|---:|---:|
| x86-64-dot-4096 | 921.224 ± 366.543 | 739.092 ± 210.060 | 0.802 |
| x86-64-clip-4096 | 730.287 ± 270.565 | 543.019 ± 170.285 | 0.744 |
| x86-64-gain-4096 | 201.501 ± 79.785 | 150.331 ± 39.106 | 0.746 |
| x86-64-dot-1048579 | 188,434.600 ± 32,053.200 | 185,642.767 ± 29,737.233 | 0.985 |
| x86-64-clip-1048579 | 158,109.000 ± 29,979.700 | 137,511.867 ± 29,947.933 | 0.87 |
| x86-64-gain-1048579 | 58,379.333 ± 9,977.600 | 62,608.267 ± 16,480.100 | 1.072 |
| avx2-dot-4096 | 410.111 ± 12.077 | 268.908 ± 146.079 | 0.656 |
| avx2-clip-4096 | 477.940 ± 11.149 | 309.137 ± 175.121 | 0.647 |
| avx2-gain-4096 | 125.275 ± 1.479 | 82.709 ± 24.144 | 0.66 |
| avx2-dot-1048579 | 171,076.567 ± 17,089.300 | 102,523.467 ± 22,144.667 | 0.599 |
| avx2-clip-1048579 | 183,439.967 ± 22,250.200 | 97,927.233 ± 20,094.200 | 0.534 |
| avx2-gain-1048579 | 90,602.233 ± 7,965.533 | 53,894.333 ± 12,902.133 | 0.595 |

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

Check out `497145b9e3c083a0791bd9f7b6019eafa52d16f4` and run the following from the repository root. Set D to the extracted comparison folder. Use a valid single CPU ID in place of 6 if needed. Python 3.14.10, GCC 16.2.1, GNU ld.bfd, Rust rustc 1.100.1 (20ddd0171 2026-11-25) (Arch Linux rust 1:1.100.1-1), Node and js-tiktoken are required. The CPU must support x86-64-v3. Use a fresh copy of the folder to keep the original measurements.

```sh
taskset -c 6 python3 -B "$D/compare.py" > "$D/results.json"
taskset -c 6 python3 -B "$D/units.py" > "$D/units.json"
python3 -B "$D/summarize.py" > "$D/results.md"
```

The two JSON result files include full stream and unit source, timings and checks. The checkout supplies the array sources and common harnesses. These are small workloads. No full application, incremental build, memory safety or blind cross-language authoring test was performed.
