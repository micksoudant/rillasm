# Byte energy

[`u64=x*x`](../../demos/energy.rk) sums squares of unsigned input bytes modulo 2⁶⁴. This computes the squared Euclidean norm of a byte vector. The stream executable prints a decimal result and newline. No syntax or extra instruction is needed.

Both compilers use `rill` and `compiler/` from [8b00b07](https://github.com/micksoudant/rillasm/commit/8b00b076d0808e20e579476e3b714f755b3a3c71). The new arm overlays only [sum_x86.py](../../compiler/sum_x86.py). This isolates the backend change from concurrent launcher and CLI changes. The control's default assembly matches explicit `--backend gcc` on the revised compiler. The checkout must emit the same default assembly as the overlay. Times below are median ± median absolute deviation on Linux x86-64, CPU 4 of one Ryzen 9 7940HS, with Python 3.14.10, GCC 16.2.1, GNU ld 2.47, rustc 1.100.1 and Go 1.27.5.

## Repeated kernel calls

Each SSE2 step splits 32 bytes into even and odd unsigned words with a mask and shift. `pmaddwd` squares each signed word in 0…255 and adds adjacent products, at most 130,050 per pair. Four independent accumulators feed one horizontal reduction per block. The entire sum of 65,536 maximum inputs fits in an unsigned 32-bit lane at 4,261,478,400. Zero extension and 64-bit addition carry that sum across blocks. Reads of 16, 8, 4 and single bytes complete partial blocks. Other expressions retain their previous routing.

| Bytes | Old ns | New ns | Old / new | Repeat old ns | Repeat new ns | Repeat ratio |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1.79 ± 0.01 | 1.41 ± 0.01 | 1.27× | 1.24 ± 0.01 | 1.85 ± 0.01 | 0.67× |
| 1 | 2.40 ± 0.01 | 1.41 ± 0.01 | 1.70× | 1.86 ± 0.02 | 2.05 ± 0.01 | 0.91× |
| 7 | 2.88 ± 0.01 | 2.06 ± 0.01 | 1.39× | 2.86 ± 0.02 | 2.06 ± 0.02 | 1.39× |
| 8 | 2.55 ± 0.04 | 2.71 ± 0.02 | 0.94× | 2.89 ± 0.03 | 2.67 ± 0.07 | 1.08× |
| 16 | 2.70 ± 0.04 | 2.86 ± 0.07 | 0.94× | 2.66 ± 0.02 | 2.36 ± 0.11 | 1.13× |
| 31 | 4.77 ± 0.03 | 2.72 ± 0.03 | 1.76× | 4.76 ± 0.02 | 2.70 ± 0.03 | 1.76× |
| 64 | 6.65 ± 0.13 | 2.92 ± 0.03 | 2.28× | 6.61 ± 0.18 | 2.88 ± 0.02 | 2.29× |
| 4,096 | 400.79 ± 4.90 | 85.23 ± 1.71 | 4.70× | 389.20 ± 1.29 | 82.94 ± 0.40 | 4.69× |
| 65,536 | 6,258.41 ± 21.52 | 1,315.36 ± 6.26 | 4.76× | 6,241.85 ± 23.17 | 1,314.54 ± 7.95 | 4.75× |
| 8,388,645 | 801,321 ± 3,466 | 180,157 ± 5,240 | 4.45× | 805,369 ± 5,881 | 169,819 ± 1,683 | 4.74× |

[First](loops.json) and [repeat](loops-repeat.json) use a [C caller](caller.c) with unaligned input, one warmup and 27 trials per size rotating the nine implementations through every position. Each batch checks its result. Before timing, 551 lengths × two patterns × nine implementations give 9,918 scalar checks per run. [Guard-page tests](../../tests/test_energy.py) separately exercise the generated C ABI at both ends of a buffer, including the 65,536 boundary and larger all-255 inputs that exceed 32 bits.

The new function takes 446 object text bytes against 645 for GCC. [Seven alternatives](measure.py) test unpacking, a later zero check, two accumulators, one or four vectors per iteration, a looped scalar epilogue and a fully scalar tail below 16 bytes. For 64 KiB the two-accumulator loop took 1,559–1,561 ns and the one-vector loop 1,683–1,684 ns. Four vectors saved about 1% at that size, cost another 152 bytes and lost on 7, 8, 15 and 32 bytes. A compact scalar epilogue saved 77 bytes and about 1% on 64 KiB but took 3.26–3.29 ns on 7 bytes. We kept two vectors and an unrolled epilogue. Results under 32 bytes are sensitive to layout and run order. The new path lost to GCC at 8 and 16 bytes in the first run and at 0 and 1 in the repeat.

## Complete programs

| Metric | Old GCC | New SSE2 | [Rust](energy.rs) | [Rust SSE2](sse2.rs) | [Go](energy.go) | [Go unrolled](unroll.go) |
|---|---:|---:|---:|---:|---:|---:|
| Build ms | 81.104 ± 0.535 | 33.126 ± 0.451 | 103.953 ± 0.984 | 120.180 ± 0.647 | 91.037 ± 0.694 | 92.938 ± 1.344 |
| Repeat ms | 80.419 ± 1.190 | 33.088 ± 0.190 | 102.917 ± 0.484 | 121.569 ± 2.256 | 92.177 ± 1.733 | 92.536 ± 3.919 |
| Run ms, 8 MiB + 37 B | 1.768 ± 0.044 | 0.762 ± 0.039 | 2.953 ± 0.044 | 1.213 ± 0.064 | 5.063 ± 0.065 | 3.973 ± 0.082 |
| Repeat ms | 1.705 ± 0.080 | 0.749 ± 0.043 | 3.011 ± 0.055 | 1.181 ± 0.105 | 5.064 ± 0.082 | 3.948 ± 0.056 |
| Run ms, 64 MiB + 37 B | 11.442 ± 0.083 | 5.558 ± 0.082 | 19.948 ± 0.143 | 6.012 ± 0.179 | 33.306 ± 0.367 | 24.824 ± 0.090 |
| Repeat ms | 11.455 ± 0.125 | 5.531 ± 0.035 | 20.049 ± 0.127 | 5.871 ± 0.136 | 33.272 ± 0.223 | 24.900 ± 0.179 |
| Executable bytes | 16,296 | 4,888 | 353,304 | 353,304 | 1,519,776 | 1,519,776 |
| Source o200k_base | 5 | 5 | 129 | 461 | 124 | 262 |
| Source cl100k_base | 5 | 5 | 127 | 460 | 122 | 261 |

For the largest regular file, the new executable was 2.06–2.07× as fast as the old one. Rust with the same four-accumulator SSE2 algorithm closed most of the gap, at 1.06–1.08× the new elapsed time. The unrolled Go implementation used four unsigned accumulators per block and took 4.47–4.50× the new elapsed time. These are selected complete programs on one machine. Process launch, driver and I/O costs contribute. The GCC arm uses the C driver and the direct arm uses the existing minimal Linux syscall driver. Library dependencies and linking policies differ. File sizes alone say little about memory cost. Token counts cover complete files including I/O, comments and whitespace. RillASM supplies a fixed driver. Measuring total agent effort requires a separate trial.

[First](streams.json) and [repeat](streams-repeat.json) use order seeds 6101 and 6102. [The runner](streams.py) shuffles programs each round. It warms once then measures nine builds in fresh directories with changed trailing whitespace or comments, followed by 15 runs per input size after warmup. Tool and filesystem caches can be warm. Rust uses `-O`, one codegen unit, panic abort and bfd. Go uses `GOAMD64=v1`, `GOMAXPROCS=1` and CGO disabled. [Exact flags](../peers/compare.py) match the existing peer harness. Opening input and output files precedes the timer. Launch, read, compute, write and exit are timed without fsync. Every result, including warmups, is checked against a byte histogram. Each build also processes every byte value 257 times. Final binaries additionally check empty, single-byte and 131,073-byte maximum-value streams. The two large inputs use 37 extra bytes to exercise a partial final read.

## Reproduce

Use the repository root with Git history including the control commit, Python, GNU binutils, GCC, rustc, Go and Node with `js-tiktoken` resolvable. Choose an available CPU in place of 4. [Verification](verify.py) checks saved samples, medians, deviations, source hashes and counts, recomputes seeded stream answers by direct summation and regenerates kernel assembly and text sizes. GNU output can differ with tool versions. Rerunning the timers writes new JSON to stdout.

```sh
python3 -B -m unittest discover -s tests -p test_energy.py -v
python3 -B bench/energy/verify.py
taskset -c 4 python3 -B bench/energy/measure.py
taskset -c 4 python3 -B bench/energy/measure.py
taskset -c 4 python3 -B bench/energy/streams.py 6101
taskset -c 4 python3 -B bench/energy/streams.py 6102
```
