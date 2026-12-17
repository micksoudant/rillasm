# Counting high bytes across read boundaries

Run [count.rk](../../demos/count.rk) on a binary stream. Count every byte in 128–255 and at EOF write the total in decimal with a newline. Empty input prints 0. A match count of 256 must print 256. The accumulator wraps modulo 2⁶⁴. Timed counts fit comfortably in 64 bits.

## Implementations

- Both RillASM rows compile the same source. The driver requires default assembly to match the direct backend. The forced GCC path includes a C stream driver.
- [Rust](count.rs) sums comparisons. [Go](count.go) adds each high bit. Both use a 65,536-byte buffer.
- [Manual Rust SSE2](sse2.rs) masks the high bits of 16 bytes and sums them in two 64-bit lanes. Shifting the sum down by seven gives the count per chunk of input. [Packed Go](packed.go) uses an eight-byte mask and math/bits.OnesCount64. The Go toolchain can dispatch to hardware instructions at runtime. Both handle the final bytes separately.

## Protocol

[measure.py](measure.py) uses the current checkout and records source hashes. It imports the toolchain flags and tokenizer helper from [the earlier comparison](../peers/compare.py). The archived revision used in that study predates widening and is excluded here. Use Linux x86-64, Python 3.10+, GNU binutils, GCC, rustc, Go, Node with js-tiktoken 1.0.21 and executable temporary storage. Pin to an available CPU and run each timing command separately. The driver always builds the checkout. For seeds 5501 and 5502 use [369e646](https://github.com/micksoudant/rillasm/commit/369e6467e8e686cbbe11260b775117c7ca5ac2e0). For seed 5503 use ecdd144. Verification reads the three archived compiler snapshots from Git history.

```sh
taskset -c 6 python3 -B bench/widen/measure.py 5501
taskset -c 6 python3 -B bench/widen/measure.py 5502
taskset -c 6 python3 -B bench/widen/measure.py 5503
python3 -B bench/widen/verify.py
```

The timing commands print JSON. [First run](result.json) and [repeat](repeat.json) use different shuffle seeds and identical data. [verify.py](verify.py) checks the stored samples, token counts, input hashes, expected answers and source hashes at the measurement revision. It reads the original sources for the first two trials through `git show` and uses the checkout for [the high-bit trial](shift.json).

Each round shuffles all implementations. Discard one warmup, then time nine fresh builds in different directories with changed whitespace or comments, allowing warm tool and library caches. Rust uses -O and one codegen unit. Go uses GOAMD64=v1, disabled CGO and GOMAXPROCS=1. Each binary must count 257 repetitions of all bytes. The last build per implementation also sees six boundary cases including 127, 128 and over 65,536 matches.

Time 15 runs per size after warmup. Files are open before timing. Each fresh process reads a regular file containing seeded pseudorandom bytes and writes the answer to another file. OS file caches can be warm. The timer includes startup, input, computation, formatting, output and process exit. Output is compared byte for byte after every run against a translation table. The verifier independently sums comparisons. Values are median ± median absolute deviation in ms. Source tokens include entire files with their formatting. RillASM supplies a driver while Rust and Go files implement I/O. These counts exclude the cost of teaching and using each language.

## Before high-bit specialization

Linux x86-64 on a Ryzen 9 7940HS, CPU 6. Python 3.14.10, GCC 16.2.1, GNU ld 2.47, rustc 1.100.1, Go 1.27.5. The two large inputs contain 64 MiB + 37 bytes each, with 33,553,595 matches. Values under tokens are o200k_base / cl100k_base.

| Program | Tokens | Build 1, ms | Build 2, ms | Run 1, ms | Run 2, ms |
|---|---:|---:|---:|---:|---:|
| RillASM direct | 6 / 6 | 46.36 ± 1.20 | 39.23 ± 1.56 | 5.57 ± 0.04 | 5.72 ± 0.08 |
| RillASM GCC | 6 / 6 | 97.91 ± 1.79 | 89.98 ± 3.22 | 11.72 ± 0.11 | 11.67 ± 0.17 |
| Rust bytewise | 126 / 124 | 124.55 ± 6.02 | 119.02 ± 9.78 | 22.47 ± 0.27 | 22.86 ± 0.38 |
| Rust SSE2 | 333 / 333 | 142.40 ± 5.99 | 137.20 ± 2.13 | 5.70 ± 0.17 | 5.85 ± 0.13 |
| Go bytewise | 122 / 120 | 107.45 ± 3.29 | 102.39 ± 1.85 | 33.31 ± 0.41 | 33.89 ± 0.33 |
| Go packed | 194 / 191 | 117.87 ± 3.52 | 102.90 ± 1.37 | 10.68 ± 0.07 | 10.92 ± 0.18 |

Every build and run passed the output checks. Manual SSE2 closed nearly all of Rust's gap on the large file. The remaining difference in each trial is smaller than the corresponding Rust MAD. This single workload and host cannot establish a general language ranking. Forced GCC changes both the generated kernel and the driver, so the timings cannot isolate the effect of code generation alone. The raw samples also cover empty input, 65,537 bytes and 8 MiB + 37 bytes.

## After high-bit specialization

[ADR-0056](../../docs/adr/0056-high-bit-reduction.md) changes the direct threshold loop. The [third trial](shift.json) reran all six programs with shuffle seed 5503 on the same core using the same inputs and measurement protocol. The only changed source digest was `compiler/sum_x86.py`. The GCC assembly digest, source token counts and executable byte counts stayed the same. All 480 executions passed, including warmups and additional checks.

| Program | Build, ms | 8 MiB + 37, ms | 64 MiB + 37, ms |
|---|---:|---:|---:|
| RillASM direct | 40.699 ± 0.631 | 0.893 ± 0.120 | 5.570 ± 0.233 |
| RillASM GCC | 94.714 ± 2.223 | 1.981 ± 0.059 | 12.130 ± 0.149 |
| Rust bytewise | 118.367 ± 1.191 | 3.638 ± 0.133 | 23.485 ± 0.174 |
| Rust SSE2 | 135.003 ± 1.826 | 1.267 ± 0.059 | 6.157 ± 0.424 |
| Go bytewise | 112.884 ± 3.379 | 5.513 ± 0.148 | 34.767 ± 0.241 |
| Go packed | 110.134 ± 6.267 | 2.316 ± 0.113 | 11.384 ± 0.339 |

RillASM direct had the lowest median for the large stream in this trial. Its 5.570 ms is close to the earlier 5.572 and 5.722 ms. The emitter versions ran in separate trials and several peer medians moved as well. These data alone cannot establish an end-to-end speedup from changing the loop.

## Isolating the high-bit loop

The [loop probe](loop.py) extracts the comparison implementation from [369e646](https://github.com/micksoudant/rillasm/commit/369e6467e8e686cbbe11260b775117c7ca5ac2e0). It tests the original saturated subtract and equality mask, a saturated subtract capped at one, and a word shift with a per-byte mask. The last variant must match the checkout's emitted assembly byte for byte. The first run preceded the compiler change. [First](loop.json) and [repeat](loop-repeat.json) record identical assembly hashes for all three variants.

The [C caller](loop.c) checks all lengths from 0 to 513 plus 4,096 and 65,536 on unaligned data. It rotates order for 15 measured rounds after warmup and checks each batch sum. Each batch processes about 32 MiB by repeating calls over the same buffer. No process or file I/O enters the timed loop. Repeat medians ± MAD in ns per call on CPU 6 follow.

| Bytes | Original | Capped difference | Shift and mask |
|---:|---:|---:|---:|
| 15 | 5.30 ± 0.04 | 8.04 ± 0.04 | 5.19 ± 0.01 |
| 16 | 1.52 ± 0.01 | 1.93 ± 0.003 | 1.93 ± 0.007 |
| 31 | 5.89 ± 0.03 | 8.63 ± 0.28 | 5.53 ± 0.03 |
| 257 | 6.50 ± 0.03 | 5.55 ± 0.04 | 5.37 ± 0.05 |
| 4,096 | 93.29 ± 1.64 | 82.44 ± 2.63 | 72.33 ± 0.51 |
| 65,536 | 1,491.28 ± 6.89 | 1,327.52 ± 9.28 | 1,169.00 ± 11.49 |

The [paired executable test](paired.py) alternated the original and revised programs for 24 pairs per size after warmup. It checked the decimal output after every execution. [Raw samples](paired.json) include startup and regular-file I/O. For 64 MiB + 37 bytes the original took 5.859 ± 0.231 ms and the revised program took 5.752 ± 0.330 ms. The smaller difference here illustrates the importance of measuring both the loop and the whole program.

Replay on the same host class, with Git history and tar.

```sh
python3 -B bench/widen/predicates.py
taskset -c 6 python3 -B bench/widen/loop.py
taskset -c 6 python3 -B bench/widen/paired.py
```
