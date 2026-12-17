# RillASM 2.0 against Rust and Go

Two standalone byte filters and three array operations on one Ryzen 9 7940HS, Linux x86-64, CPU 6. The control is [b9347e0](https://github.com/micksoudant/rillasm/commit/b9347e0e0ac896768fa10873ee5b226d38e007c6), with Python 3.14.10, GCC 16.2.1, GNU ld 2.47, rustc 1.100.1 and Go 1.27.5. [Verification](verify.py) also compares the checkout's two executables and both sets of library assembly byte for byte with that control on this host. Build times refer to the pinned compiler. All times are medians ± median absolute deviation. Lower is better.

## Complete programs

The [repeat run](repeat.json) used [tuned peer programs](tuned/) and the [RillASM demos](../../demos/). Times include launching the process. The two large inputs have 37 extra bytes so the last buffer is partial.

| Work in ms | RillASM | Rust | Go |
|---|---:|---:|---:|
| Build ROT13 | 37.348 ± 1.617 | 107.226 ± 0.906 | 92.867 ± 1.479 |
| Build posterize | 39.978 ± 2.227 | 118.493 ± 8.711 | 113.999 ± 6.465 |
| ROT13, 8 MiB + 37 | 2.400 ± 0.093 | 2.831 ± 0.058 | 4.886 ± 0.137 |
| Posterize, 8 MiB + 37 | 2.078 ± 0.106 | 2.625 ± 0.078 | 3.637 ± 0.238 |
| ROT13, 64 MiB + 37 | 16.232 ± 0.873 | 16.246 ± 0.648 | 29.018 ± 0.471 |
| Posterize, 64 MiB + 37 | 13.590 ± 0.666 | 15.408 ± 0.398 | 18.479 ± 0.254 |

In the [first comparison](first.json), Rust's locked standard streams took 30.17 ms for large ROT13. Cloning the file descriptors into File handles bypassed line buffering. Rust reached 16.65 ms against RillASM's 16.56 in the [first tuned run](tuned.json). Both tuned comparisons are effectively ties on this task. Go switched to four lookups at once for ROT13 and packed eight-byte arithmetic for posterization. The latter cut its large posterize median from 45.27 to 19.32 ms in the first tuned run. That run measured 14.83 ms for RillASM and 15.70 ms for Rust. These are selected implementations, with room for further tuning on every side.

| Combined source, o200k_base | RillASM | Rust | Go |
|---|---:|---:|---:|
| Original two filters | 33 | 287 | 337 |
| Tuned two filters | 33 | 359 | 483 |
| Three array kernels | 31 | 249 | 148 |

Full files include whitespace, explicit Rust and Go stream handling, Rust library C ABI wrappers and Go noinline directives. RillASM provides a fixed stream driver and loop structure. Array harnesses are excluded. [The ledger](../../docs/LEDGER.md#rust-and-go-comparisons) also gives cl100k_base counts. These numbers measure source length only. Total agent effort, correctness on new tasks, general-purpose applications and other hardware remain open.

Stripped ROT13 and posterize executables were 4,888 bytes each for RillASM, 345,112 each for tuned Rust, and 1,319,072 and 1,323,168 respectively for tuned Go. The direct SSE2 programs use a minimal Linux syscall driver. Linked libraries, runtime facilities and dynamic dependencies differ. File sizes alone do not measure memory use.

[The driver](compare.py) shuffles tool order each round. It discards one warmup, measures nine builds in fresh directories with changed trailing whitespace or comments, then runs the final binaries 15 times per size after warmup. Tool and filesystem caches can be warm. Builds time the compiler and linker, excluding source generation. Rust uses rustc -O, one codegen unit, panic abort and the bfd linker. Go uses its build cache, GOAMD64=v1, CGO disabled and GOMAXPROCS=1. Each binary must translate 257 repetitions of every byte. Timed runs read seeded data from regular files and write to a warm filesystem without fsync. Files open before timing. Output comparison to an independent byte translation table follows every run, including empty and 4,096-byte inputs. A large fraction of elapsed time can come from process and file operations.

## Array operations without file I/O

[Raw samples](arrays/result.json) use ns per call, including the loop in the caller. The first target is baseline x86-64. The second uses RillASM AVX2 and x86-64-v3 for Rust and Go. Those feature sets differ. RillASM uses GCC at baseline and for gain on both targets. The AVX2 dot and clip routines use its direct emitter.

| Target | Operation | Elements | RillASM | Rust | Go |
|---|---|---:|---:|---:|---:|
| Base | dot | 4,096 | 548.57 ± 1.69 | 525.94 ± 2.76 | 1748.00 ± 6.42 |
| Base | clip | 4,096 | 440.12 ± 1.28 | 369.29 ± 2.11 | 1756.68 ± 14.00 |
| Base | gain | 4,096 | 114.35 ± 0.71 | 110.72 ± 0.61 | 1751.72 ± 11.15 |
| Base | dot | 1,048,579 | 164,804 ± 8,765 | 160,183 ± 12,275 | 453,154 ± 3,042 |
| Base | clip | 1,048,579 | 132,382 ± 5,202 | 118,256 ± 7,325 | 454,378 ± 3,640 |
| Base | gain | 1,048,579 | 46,412 ± 877 | 45,142 ± 1,725 | 449,574 ± 2,577 |
| AVX2 / v3 | dot | 4,096 | 116.89 ± 0.76 | 115.92 ± 1.17 | 953.09 ± 2.85 |
| AVX2 / v3 | clip | 4,096 | 123.53 ± 7.91 | 120.27 ± 1.75 | 1297.06 ± 4.12 |
| AVX2 / v3 | gain | 4,096 | 55.83 ± 0.27 | 53.96 ± 0.02 | 1318.42 ± 2.28 |
| AVX2 / v3 | dot | 1,048,579 | 98,542 ± 10,265 | 94,597 ± 5,118 | 278,354 ± 9,165 |
| AVX2 / v3 | clip | 1,048,579 | 106,508 ± 9,885 | 102,670 ± 11,898 | 344,593 ± 5,906 |
| AVX2 / v3 | gain | 1,048,579 | 41,870 ± 1,576 | 43,205 ± 2,522 | 358,001 ± 956 |

Rust had lower medians than RillASM in 11 of 12 cells. Several are close relative to spread. Go had higher medians in all 12. [The driver](arrays/measure.py) shuffles six binaries across three process rounds. Each caller checks 12 lengths including zero, vector tails and both measured sizes. It warms each size, then measures seven batches of roughly 16 million elements each, checking wrapped dot sums and every output element. The 21 batch samples share three processes. RillASM and [Rust](arrays/kernels.rs) link to the [same C caller](arrays/bench.c). [Go](arrays/kernels.go) uses a [separate caller](arrays/bench.go), native slices, noinline functions and disabled garbage collection. Inputs are deterministic and buffers are reused.

## Can the clamp run faster?

Yes, with a tradeoff. An [exploratory rerun](unroll.json) enabled GCC loop unrolling on RillASM's emitted C for baseline x86-64. It took 340.58 ± 2.98 ns versus 440.83 ± 1.14 ns for 4,096 elements. GCC compilation alone rose from 30.92 to 39.62 ms. Object text grew from 784 to 2,305 bytes. The large dot median increased from 159 to 164 µs, within the variation of the unrolled sample.

A [loop hint](hint.json) produced identical assembly to the control. A [function-only optimization attribute](function.json) cut the 4,096-element clip median from 446.08 to 348.65 ns and grew text to 1,520 bytes. The large arrays showed substantial run-to-run variation. Each trial reruns its own baseline. These post-hoc experiments leave compiler defaults unchanged. A future selection rule needs unseen kernels, size budgets and a check for regressions.

## Replay

Use a full Git checkout, Linux on a CPU supporting x86-64-v3, the toolchains above, tar, GNU binutils, an executable temporary directory, Node and js-tiktoken 1.0.21. Choose an available core. Run each timing program separately.

```sh
python3 -B bench/peers/verify.py
taskset -c 6 python3 -B bench/peers/compare.py 708
taskset -c 6 python3 -B bench/peers/compare.py 771 --tuned
taskset -c 6 python3 -B bench/peers/compare.py 424 --tuned
taskset -c 6 python3 -B bench/peers/arrays/measure.py
taskset -c 6 python3 -B bench/peers/unroll.py
taskset -c 6 python3 -B bench/peers/unroll.py --hint
taskset -c 6 python3 -B bench/peers/unroll.py --function
```

The timing programs print JSON. The verifier checks the saved samples and hashes without retiming. The controls execute code from the pinned Git revision.
