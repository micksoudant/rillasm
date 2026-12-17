# Counting high bytes across read boundaries

Run [count.rk](../../demos/count.rk) on a binary stream. Count every byte in 128–255 and at EOF write the total in decimal with a newline. Empty input prints 0. A match count of 256 must print 256. The accumulator wraps modulo 2⁶⁴. Timed counts fit comfortably in 64 bits.

## Implementations

- Both RillASM rows compile the same source. The driver requires default assembly to match the direct backend. The forced GCC path includes a C stream driver.
- [Rust](count.rs) sums comparisons. [Go](count.go) adds each high bit. Both use a 65,536-byte buffer.
- [Manual Rust SSE2](sse2.rs) masks the high bits of 16 bytes and sums them in two 64-bit lanes. Shifting the sum down by seven gives the count per chunk of input. [Packed Go](packed.go) uses an eight-byte mask and math/bits.OnesCount64. The Go toolchain can dispatch to hardware instructions at runtime. Both handle the final bytes separately.

## Protocol

[measure.py](measure.py) uses the current checkout and records source hashes. It imports the toolchain flags and tokenizer helper from [the earlier comparison](../peers/compare.py). The archived revision used in that study predates widening and is excluded here. Use Linux x86-64, Python 3.10+, GNU binutils, GCC, rustc, Go, Node with js-tiktoken 1.0.21 and executable temporary storage. Pin to an available CPU and run each timing command separately.

```sh
taskset -c 6 python3 -B bench/widen/measure.py 5501
taskset -c 6 python3 -B bench/widen/measure.py 5502
python3 -B bench/widen/verify.py
```

The timing commands print JSON. [First run](result.json) and [repeat](repeat.json) use different shuffle seeds and identical data. [verify.py](verify.py) checks the stored samples, token counts, input hashes, expected answers and source hashes at the measurement revision. Use the original commit to verify when compiler files have changed.

Each round shuffles all implementations. Discard one warmup, then time nine fresh builds in different directories with changed whitespace or comments, allowing warm tool and library caches. Rust uses -O and one codegen unit. Go uses GOAMD64=v1, disabled CGO and GOMAXPROCS=1. Each binary must count 257 repetitions of all bytes. The last build per implementation also sees six boundary cases including 127, 128 and over 65,536 matches.

Time 15 runs per size after warmup. Files are open before timing. Each fresh process reads a regular file containing seeded pseudorandom bytes and writes the answer to another file. OS file caches can be warm. The timer includes startup, input, computation, formatting, output and process exit. Output is compared byte for byte after every run against a translation table. The verifier independently sums comparisons. Values are median ± median absolute deviation in ms. Source tokens include entire files with their formatting. RillASM supplies a driver while Rust and Go files implement I/O. These counts exclude the cost of teaching and using each language.

## Results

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
