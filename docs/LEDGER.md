# RillASM 2.x evidence ledger

## 2026-12-17 · 2.0.0-dev baseline

All baseline rows and replay instructions through “First native filter timings” refer to [a0cc8f6](https://github.com/micksoudant/rillasm/tree/a0cc8f6b201e63157d56f5b9a2c3ac3601490b81). Check out that revision to reproduce them. [Prototype measurements](https://github.com/micksoudant/rillasm/blob/262e0f9f96c831b763e1b1e88ea1d4e4d518809a/docs/LEDGER.md) belong to the earlier implementation. No performance or agent comparison carries forward.

### Executable byte filters

| Program | o200k_base | cl100k_base | Independent expected output |
|---|---:|---:|---|
| [ASCII ROT13](../demos/rot13.rk) | 34 | 34 | Swap the two halves of each ASCII alphabet. Preserve every other byte. |
| [Grayscale posterization](../demos/posterize.rk) | 15 | 15 | Map four intervals of 64 input levels to 0, 85, 170 and 255. |

Counts use js-tiktoken 1.0.21 on each full UTF-8 source file including its final newline. The compiler supplies a common stream driver. These totals exclude that driver, instructions, checks, retries and tool traffic.

[Both filters](../tests/test_demos.py) passed a run over all 256 byte values and 12 executions of each built binary. Exact stdout matched independent byte tables on empty input, lengths around 16, 32 and 65,536, and a seeded 1,048,613-byte stream. This covers one input byte per output byte.

### Native interfaces and arithmetic

The [independent C caller](../tests/test_native.py) checks generated declarations against explicit prototypes and links the assembly from the CLI. All eight configurations passed on Linux with a Ryzen 9 7940HS, GCC 16.2.1, cross GCC 16.2.0 and QEMU 11.1.4.

| Configurations | Cases per configuration | Calls passed |
|---|---:|---:|
| Portable GCC on x86-64, x86-64, AVX2 auto, AArch64 under QEMU | 1,299 | 5,196 |
| Direct AVX2 with unroll 1, 2, 4 and 8 | 1,290 | 5,160 |

Each configuration exercised five u32 kernels at every length from 0 through 257. Tests compare both orders of predicate multiplication, variable shifts, nested selection, an output between inputs, two scalars, an unused argument and output guards. The four general configurations added nine calls each for wrapping, clipping, rotations, ordered sums and separate floating-point rounding across six widths. Counts include repeated cases across configurations. No native ARM run, exhaustive numerical proof, benchmark against Rust or Go, or blind agent trial is implied.

### Replay

Run from the checkout root with GCC and an executable temporary directory. Direct tests require AVX2. For the emulated route put aarch64-linux-gnu-gcc with static libraries and qemu-aarch64-static or qemu-aarch64 on PATH. Check for skipped configurations before comparing counts.

```sh
python3 -B -m unittest discover -s tests -p test_native.py -v
python3 -B -m unittest discover -s tests -p test_demos.py -v
```

With js-tiktoken installed, reproduce source counts separately.

```sh
node - <<'JS'
const fs = require('fs'), tok = require('js-tiktoken')
for (const name of ['o200k_base', 'cl100k_base']) {
  const enc = tok.getEncoding(name)
  for (const file of ['skills/rillasm/SKILL.md', 'demos/kernels.rk', 'demos/rot13.rk', 'demos/posterize.rk'])
    console.log(name, file, enc.encode(fs.readFileSync(file, 'utf8')).length)
}
JS
```

### Direct parser and code generation

The [147-token skill](../skills/rillasm/SKILL.md) and [31-token library](../demos/kernels.rk) have the same counts in both tokenizers. The tests compile the skill examples and execute the byte filter. Teaching cost per correct solution still requires fresh trials.

The two numerical suites reuse independent test designs with a new driver for the standalone compiler. No prototype parser or compiler is loaded. These counts repeat inputs across targets and are separate from the CLI tests above.

| Suite | Coverage | Calls passed |
|---|---|---:|
| [Operators](../bench/operators/result.json) | 392 ordered binary compositions and 92 select expressions, each as map and sum. 19 thresholds × 18 lengths × 3 routes | 993,168 |
| [Typed](../bench/typed/result.json) | 13 kernels × 8 settings × 21 lengths × 4 routes | 8,736 |

The integer matrix also rejects 36 comparison chains. It runs on x86-64 GCC, direct AVX2 and QEMU AArch64. The typed suite uses portable GCC on x86-64, x86-64 GCC, AVX2 auto and QEMU AArch64. The typed paths cover all six widths and selected finite floating-point values. These tests are bounded. Assembly hashes depend on compiler version.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B bench/operators/check.py
python3 -B bench/typed/check.py
```

### First native filter timings

The [timing driver](../bench/filters.py) measures a fresh build and a separate process reading and writing regular files, with no fsync. Every result matched an independent lookup table. Seed 217, 8,388,645 input bytes, Linux Ryzen 9 7940HS CPU 6, GCC 16.2.1, portable target, warm file cache. Each series has one warmup and 11 measurements. Median ± median absolute deviation in milliseconds.

| Build strategy | ROT13 build | ROT13 run | Posterize build | Posterize run |
|---|---:|---:|---:|---:|
| [Separate driver at -O3](../bench/filters-before.json) | 91.09 ± 2.18 | 4.00 ± 0.09 | 84.68 ± 0.87 | 3.81 ± 0.07 |
| [Single C translation unit](../bench/filters-inline.json) | 87.05 ± 0.62 | 4.04 ± 0.06 | 81.95 ± 3.57 | 3.91 ± 0.13 |
| [Selected separate driver at -O1](../bench/filters.json) | 86.37 ± 1.00 | 3.96 ± 0.05 | 82.50 ± 0.55 | 3.87 ± 0.12 |

Run `taskset -c 6 python3 -B bench/filters.py` for the selected path. The earlier rows record exploratory variants. The separate path links the assembly from the normal emitter and compiles only the stream driver at -O1. GCC still optimizes kernels at -O3. The single translation unit compiled the stream driver and kernel together in one compiler invocation. It required another build path. Runs took place in series. Differences of this size do not establish a general speed advantage. No comparison to an optimized peer or to an earlier release was measured.

## 2026-12-17 · Compact streams and direct emission

[ADR-0053](adr/0053-basic-efficiency.md) measures each change separately against the first 2.0 compiler. No Rust or Go comparison was run.

### Source and agent cost

Full-file o200k_base / cl100k_base counts include final newlines. Repeat the Node snippet above on the current checkout.

| File | a0cc8f6 | Revised |
|---|---:|---:|
| [ROT13](../demos/rot13.rk) | 34 / 34 | 25 / 25 |
| [Posterize](../demos/posterize.rk) | 15 / 15 | 8 / 8 |
| [Library](../demos/kernels.rk) | 31 / 31 | 31 / 31 |
| [Skill](../skills/rillasm/SKILL.md) | 147 / 147 | 121 / 120 |

The [first pilot](../bench/author/README.md) lost first-pass parity. The original guide passed 16/16 tasks. With the 114-token guide, GPT-6.3 Astra passed 6/8 and GPT-6.2 Sol passed 7/8. All three misses used unsupported division. Astra's visible o200k tokens per correct result rose from 94.75 to 110.33. Sol went from 94.75 to 94.71. The [pilot counts](../bench/author/pilot.json) exclude a permission clarification in one control context, a protocol deviation. The [compiler replay](../bench/author/replay.json) passed all 16 candidate tasks after adding unsigned division by nonzero literals. It reuses drafts and earns no new first-pass credit.

The [separate follow-up](../bench/author/transfer/README.md) used the same updated compiler in both arms. Each model had two fresh authors per guide, each completing the same four tasks without tools or retries. Both guides scored 8/8 per model. For each model the [revised results](../bench/author/transfer/results.json) show 102 → 74 source tokens in aggregate and 80 → 70 visible o200k tokens per correct task, a 12.5% saving including instructions. The cl100k cost was 79.75 → 69.50. This single brief tests guidance and syntax together. It cannot establish improved accuracy, skill discovery, billing savings or general transfer.

### Builds and byte streams

The [speed driver](../bench/speed/check.py) compiles identical explicit declarations under a0cc8f6 and the revised default, isolating compiler changes from source compression. [Recorded samples](../bench/speed/result.json) use Linux x86-64, Ryzen 9 7940HS CPU 6, Python 3.14.10, GCC 16.2.1 and GNU ld 2.47. Each cell gives baseline → revised median ± MAD in ms, one warmup then shuffled pairs. Builds include launch and linking. Runs include process startup and regular-file I/O with warm caches and no fsync. Every executable passed all 256 bytes. Every timed output matched a separate lookup table.

| Filter | Fresh build, 9 pairs | Run 4,096 bytes, 17 pairs | Run 8,388,645 bytes, 17 pairs | Executable bytes |
|---|---:|---:|---:|---:|
| ROT13 | 90.66 ± 1.57 → 38.22 ± 1.00 | 0.348 ± 0.007 → 0.140 ± 0.002 | 3.865 ± 0.057 → 2.194 ± 0.065 | 16,328 → 4,888 |
| Posterize | 89.78 ± 2.01 → 41.42 ± 1.22 | 0.355 ± 0.005 → 0.146 ± 0.005 | 3.852 ± 0.104 → 2.043 ± 0.116 | 16,328 → 4,888 |
| Identity | 80.50 ± 0.55 → 39.30 ± 0.57 | 0.357 ± 0.009 → 0.144 ± 0.006 | 3.522 ± 0.032 → 2.000 ± 0.040 | 16,376 → 4,888 |

The identity control also improved 1.76× on the large stream. Its empty-input median fell from 0.337 to 0.128 ms. The two demos improved 1.76× and 1.89× on large inputs. These measurements include the new stream driver, instruction selection and linking changes. They cannot isolate SIMD throughput or measure peak memory.

For 16 distinct edited builds, five shuffled rounds took **1,443.66 ± 16.10 ms** for separate baseline invocations, **626.17 ± 30.22 ms** for separate revised invocations and **96.73 ± 3.39 ms** in one revised batch including startup. Batching was 14.93× faster than baseline and 6.47× faster than separate revised processes. Each demo had eight different output XOR masks. All jobs compiled and linked. These totals describe a full batch, while individual demo builds improved 2.37× and 2.17×.

For [32 distinct JSON checks](../bench/speed/checks.json), all returned the exact expected signatures. Five shuffled rounds took 704.08 ± 12.71 ms for individual baseline processes, 721.68 ± 25.42 ms for individual revised processes and 24.63 ± 0.24 ms for one revised batch. The separate invocation median regressed 2.5%. The batch was 28.59× faster than baseline. A [separate startup probe](../bench/speed/startup.json) over 31 runs measured 7.66 ± 0.44 ms for empty Python, 23.26 ± 0.70 ms for the version command and 24.10 ± 1.46 ms for checking ROT13. These commands do no native code generation or linking.

### Invariant sums

The [direct AVX2 benchmark](../bench/invariant/README.md) on CPU 4 measured 12 rotating batches. At 65,536 elements, the invariant sum `repeat xk=k+1` fell from 862.377 ± 1.911 to 1.675 ± 0.005 ns per call, 514.8×. GCC already eliminated that loop. The array-reading control retained identical assembly and measured 1,747.066 → 1,750.417 ns. At zero length the control slowed from 2.094 to 2.723 ns despite identical code, showing sensitivity to layout and measurement conditions. The [raw data](../bench/invariant/result.json) include all six lengths. This optimization applies only when every summand is independent of the array.

### Reproduce this wave

Use Linux x86-64 with AVX2, Git history including a0cc8f6, tar, GNU binutils, GCC, an executable temporary directory and js-tiktoken. The first command regrades the original pilot at [20eda46](https://github.com/micksoudant/rillasm/commit/20eda4650f83cd1fa2431ba067510533a6d28202) or the compiler replay at the revised checkout. Use the revised checkout for the remaining commands.

```sh
python3 -B bench/author/check.py
python3 -B bench/author/transfer/check.py
taskset -c 6 python3 -B bench/speed/check.py
taskset -c 6 python3 -B bench/speed/checks.py
taskset -c 6 python3 -B bench/speed/startup.py
taskset -c 4 python3 -B bench/invariant/measure.py
```

## 2026-12-17 · ADR-0054 experiments

These three [ADR-0054](adr/0054-compiler-experiments-and-peer-baseline.md) prototypes leave the development CLI unchanged. Replays matched the saved token totals, native output digests and fusion assembly digests. The timing summaries below use the original samples, with medians and median absolute deviations recomputed from those samples. Timing studies used Linux x86-64 on a Ryzen 9 7940HS with GCC 16.2.1.

### Repeated edits

The [protocol replay](../bench/protocol/README.md) starts with [archived answer 01](../bench/author/transfer/answers.json) and scripts 12 edits to four declarations. Each arm passed all 16 results after two repairs. The compiler rejected division by zero. An independent comparison caught a wrong result at byte 128. [Visible token totals](../bench/protocol/result.json) include the guide, requests, source replies, 18 check commands, diagnostics and retries. In o200k_base / cl100k_base the ordinary exchange cost 845 / 841, shorter prompts cost 733 / 728 and expression-only edits with those prompts cost 691 / 686. Keeping signatures at the host saved 42 tokens beyond shorter prompts. Two additional divisor errors would erase that saving. This fixed transcript measures neither fresh-agent accuracy nor the cost of restoring lost context.

### Fresh process builds

The [native startup replay](../bench/native-start/README.md) used CPU 3 and identical a0cc8f6 sources for ROT13 and posterize, respectively 34 and 15 tokens on either encoding. The experimental C compiler fills a prelinked executable with a 256-byte lookup table. Each scalar and AVX-512 VBMI target passed 648 executions of 72 programs and rejected 28 invalid inputs. [Samples](../bench/native-start/result.json) include both Git controls, 15 shuffled rounds per check and build, and 21 per run with warm file caches.

| Filter | Build b9347e0 → scalar, ms | Run b9347e0 → scalar → VBMI, ms |
|---|---:|---:|
| ROT13 | 36.513 ± 1.261 → 0.389 ± 0.016 | 3.883 ± 0.088 → 5.461 ± 0.122 → 3.743 ± 0.227 |
| Posterize | 36.314 ± 1.181 → 0.446 ± 0.042 | 3.809 ± 0.146 → 5.849 ± 0.246 → 3.835 ± 0.177 |

Each native check and build had a median below 1 ms. Preparing the compilers took 117.7 and 120.5 ms once each, excluded above. Scalar execution regressed on both 8 MiB + 37 byte streams including file I/O. VBMI needs newer hardware. The separate parser accepts one u8 filter and lacks library support, full diagnostics and atomic replacement.

### Fusion of successive maps

The [fusion replay](../bench/fusion/README.md) combined [six stages](../bench/fusion/cases.rk) with current ROT13 and posterize sources, respectively 110, 25 and 8 full-file tokens on either encoding. Four pipelines passed independent byte tables and output bounds checks on direct SSE2 and GCC, including zero and partial vectors. [Twelve alternating pairs per size](../bench/fusion/result.json) on CPU 8 measured array calls only. At 16 MiB + 37 bytes, SSE2 bit reversal fell from 3.374 ± 0.339 to 1.563 ± 0.150 ms. At 4,096 bytes, GCC ROT13 then lowercase rose from 400.44 ± 11.37 to 494.73 ± 5.11 ns. The same GCC pipeline lost at 257 and 65,536 bytes. A fused chain of 17 masks exhausted SSE2 registers. Only unary u8 maps with unobserved intermediates qualify. Physical traffic, tiled alternatives and build costs remain unmeasured.

### Rust and Go comparisons

CPU 6, RillASM b9347e0, rustc 1.100.1 and Go 1.27.5. Full-file source counts use o200k_base / cl100k_base. The compiler supplies RillASM stream I/O. Rust and Go programs include it explicitly. Library counts exclude benchmark callers but include Rust C ABI wrappers and Go noinline directives. These counts omit authoring and repair costs.

| Source | RillASM | Rust | Go |
|---|---:|---:|---:|
| [Initial ROT13](../bench/peers/rot13.rs) | 25 / 25 | 165 / 162 | 201 / 197 |
| [Initial posterize](../bench/peers/posterize.go) | 8 / 8 | 122 / 122 | 136 / 133 |
| [Tuned ROT13](../bench/peers/tuned/rot13.rs) | 25 / 25 | 201 / 198 | 272 / 268 |
| [Tuned posterize](../bench/peers/tuned/posterize.go) | 8 / 8 | 158 / 158 | 211 / 208 |
| [Dot, clip and gain together](../bench/peers/arrays/) | 31 / 31 | 249 / 245 | 148 / 153 |

The [CLI driver](../bench/peers/compare.py) checked each binary on 257 repetitions of all byte values. Every timed output matched a separate translation table. Each cell below gives median ± MAD in ms for [tuned peers](../bench/peers/tuned.json), with nine shuffled builds or 15 runs after warmup. Runs include startup and regular-file I/O for 64 MiB + 37 bytes. Builds use fresh paths and allow warm toolchain caches.

| Work | RillASM | Rust | Go |
|---|---:|---:|---:|
| Build ROT13 | 43.02 ± 1.85 | 114.09 ± 4.39 | 101.37 ± 2.17 |
| Build posterize | 39.93 ± 3.29 | 115.69 ± 2.45 | 102.74 ± 3.44 |
| Run ROT13 | 16.56 ± 0.73 | 16.65 ± 0.62 | 30.11 ± 0.84 |
| Run posterize | 14.83 ± 0.42 | 15.70 ± 0.44 | 19.32 ± 0.84 |

After tuning Rust I/O, the [initial ROT13 gap](../bench/peers/first.json) of 16.55 versus 30.17 ms shrank to less than either MAD, including on [repeat](../bench/peers/repeat.json) at 16.23 versus 16.25 ms. File timings cannot isolate kernel speed.

The [array driver](../bench/peers/arrays/measure.py) checks 12 lengths including zero and vector tails. [Twenty-one batches per cell](../bench/peers/arrays/result.json) span three processes and exclude startup and compilation. Rust had lower medians than RillASM in 11 of 12 comparisons across three kernels, two sizes and two target levels. Several gaps were within sample spread. For 4,096-element baseline clip, RillASM, Rust and Go took 440 ± 1, 369 ± 2 and 1,757 ± 14 ns per call. At 1,048,579 elements the higher-target gain medians were 41.87 ± 1.58, 43.20 ± 2.52 and 358.00 ± 0.96 µs. At the higher level RillASM used AVX2 while Rust and Go targeted x86-64-v3. RillASM and Rust share a C caller. Go uses slices, its own caller and disabled GC. Results apply to these implementations and inputs.

Replay from the checkout root with Git history, the toolchains above, GNU binutils, tar, js-tiktoken, executable temporary storage and an x86-64-v3 host.

```sh
taskset -c 6 python3 -B bench/peers/compare.py 708
taskset -c 6 python3 -B bench/peers/compare.py 771 --tuned
taskset -c 6 python3 -B bench/peers/compare.py 424 --tuned
taskset -c 6 python3 -B bench/peers/arrays/measure.py
```

### After the independent review

[Two reproductions](FOUNDATIONS.md) led to input protection and floating literal fixes. All 27 tests passed with the AArch64 cross setup. The integer and typed oracle replays matched the archived results for 993,168 and 8,736 calls respectively. [The peer verifier](../bench/peers/verify.py) confirmed unchanged RillASM filter executables and array assembly against b9347e0 on this host.

[Unsigned cancellation](../bench/invariant/README.md#cancelling-an-input-that-appears-twice) reduced a synthetic 4,096-element invariant sum from 116.83 ± 1.06 to 1.70 ± 0.003 ns per call on CPU 4. The input-dependent control rose from 61.81 ± 0.41 to 62.70 ± 0.80 ns. [Function-level unrolling](../bench/peers/function.json) on CPU 6 lowered 4,096-element clip from 446.08 ± 3.82 to 348.65 ± 2.65 ns but grew total text from 784 to 1,520 bytes. The unrolling probes remain separate from the compiler.

## 2026-12-17 · ADR-0055 widening sums

The [count demo](../demos/count.rk) uses `u64=x>127` to accumulate high bytes across reads. The [widening decision](adr/0055-widening-sums.md) separates byte inputs from arithmetic and result width. The [benchmark](../bench/widen/README.md) compares six compiled programs on Linux x86-64, Ryzen 9 7940HS CPU 6, rustc 1.100.1, Go 1.27.5 and GCC 16.2.1. Source counts are full files under o200k_base / cl100k_base. The compiler supplies RillASM I/O. Agent teaching, tool and repair costs are unmeasured.

[First trial](../bench/widen/result.json) and [repeat](../bench/widen/repeat.json) used shuffled orders. Each trial timed nine builds per program and 15 executions per size after warmup. All 960 executions across both trials, including warmups, per-build checks and extra boundary cases, matched the reference. The 64 MiB + 37 byte input had 33,553,595 matches. Values below are medians ± MAD in ms. Runs include process startup and regular-file I/O.

| Program | Tokens | Repeat build | Large run | Large repeat |
|---|---:|---:|---:|---:|
| RillASM direct | 6 / 6 | 39.23 ± 1.56 | 5.57 ± 0.04 | 5.72 ± 0.08 |
| RillASM GCC | 6 / 6 | 89.98 ± 3.22 | 11.72 ± 0.11 | 11.67 ± 0.17 |
| Rust bytewise | 126 / 124 | 119.02 ± 9.78 | 22.47 ± 0.27 | 22.86 ± 0.38 |
| Rust SSE2 | 333 / 333 | 137.20 ± 2.13 | 5.70 ± 0.17 | 5.85 ± 0.13 |
| Go bytewise | 122 / 120 | 102.39 ± 1.85 | 33.31 ± 0.41 | 33.89 ± 0.33 |
| Go packed | 194 / 191 | 102.90 ± 1.37 | 10.68 ± 0.07 | 10.92 ± 0.18 |

Direct RillASM and manual Rust SSE2 were close on this workload. The large-file median gap was smaller than the Rust SSE2 MAD in each trial. The GCC path also changes the stream driver. Replay with `taskset -c 6 python3 -B bench/widen/measure.py 5501` and seed 5502, then check saved evidence with `python3 -B bench/widen/verify.py` at the measurement revision.

## 2026-12-17 · ADR-0056 high-bit reduction

The [revised emitter](adr/0056-high-bit-reduction.md) counts high bytes by shifting and masking. [Seed 5503](../bench/widen/shift.json) repeats the six CLI comparisons with identical inputs on CPU 6. The demo remains six source tokens on both encodings. Each cell reports median ± MAD across nine builds or 15 executions after warmup. All 480 executions passed, including warmups and extra checks.

| Program | Build, ms | 8 MiB + 37, ms | 64 MiB + 37, ms |
|---|---:|---:|---:|
| RillASM direct | 40.699 ± 0.631 | 0.893 ± 0.120 | 5.570 ± 0.233 |
| RillASM GCC | 94.714 ± 2.223 | 1.981 ± 0.059 | 12.130 ± 0.149 |
| Rust bytewise | 118.367 ± 1.191 | 3.638 ± 0.133 | 23.485 ± 0.174 |
| Rust SSE2 | 135.003 ± 1.826 | 1.267 ± 0.059 | 6.157 ± 0.424 |
| Go bytewise | 112.884 ± 3.379 | 5.513 ± 0.148 | 34.767 ± 0.241 |
| Go packed | 110.134 ± 6.267 | 2.316 ± 0.113 | 11.384 ± 0.339 |

The earlier large RillASM medians were 5.572 and 5.722 ms in separate trials. The end-to-end change is small relative to spread. [Replay instructions](../bench/widen/README.md#protocol) cover all three trials. The verifier reads the first two sets of source files at 369e646 and the third from the checkout.

The [isolated loop](../bench/widen/README.md#isolating-the-high-bit-loop) reduced the median for a 65,536-byte call by 21–22% across two trials. The 16-byte median increased in both. The [paired file run](../bench/widen/paired.json) changed from 5.859 ± 0.231 to 5.752 ± 0.330 ms at 64 MiB + 37 bytes, within sample variation. All 34 tests and 124,360 independent predicate calls passed.

## 2026-12-17 · ADR-0057 grouped width pilot

The [frozen protocol](../bench/author/width/README.md) at [863bb79](https://github.com/micksoudant/rillasm/commit/863bb79) paired a new authoring brief with a second brief including interface-preserving edits. Each guide received one attempt per brief per model. The six GPT-6.3 Astra sessions returned unrelated status messages. All six failed the line-count rule. The [response record](../bench/author/width/answers.json) retains their token lengths only and the exact six GPT-6.2 Sol drafts. **The cross-model comparison is invalid.** Neither candidate met the [adoption criteria](adr/0057-grouped-widths.md).

For Sol, pairs below give o200k_base / cl100k_base tokens. Each visible total charges both prompts including the guide twice and both full answers, including errors. No author commands, retries or feedback occurred. Grading and private reasoning are excluded.

| Guide | Correct A + B | Guide once | Source A + B | Visible total | Visible per correct line |
|---|---:|---:|---:|---:|---:|
| Base | 5 + 5 | 140 / 139 | 106 / 106 | 652 / 650 | 65.20 / 65.00 |
| Split | 4 + 5 | 128 / 127 | 95 / 95 | 617 / 615 | 68.56 / 68.33 |
| Packed | 3 + 3 | 124 / 123 | 81 / 82 | 595 / 594 | 99.17 / 99.00 |

Slot 02 copied a grouped width suffix into a named signature. Slot 06 wrote the implicit output letter on both grouped maps. Slot 07 packed width digits into two named signatures. An independent check expanded the valid grouped forms and compared all 25 passing lines with reference typed operations and x86-64 assembly. The shorter drafts cost more per correct line on both tokenizers. This pilot varied the guide and spelling together, with one Sol answer per cell. It measured no build or runtime changes. Retire both briefs and test explicit rules for omitted outputs and named signatures on unseen tasks.

## 2026-12-17 · ADR-0058 guide follow-up

The [follow-up protocol](../bench/author/width/followup/README.md) at [63e0301](https://github.com/micksoudant/rillasm/commit/63e0301) charged a shared notice, guide, brief and complete reply for each session. Four of six [brief C](../bench/author/width/followup/c.txt) sessions returned unrelated status messages despite the notice. This included all three GPT-6.3 Astra sessions and the GPT-6.2 Sol grouped-width session. The [response record](../bench/author/width/followup/answers.json) preserves their lengths only. All six sessions cost 1,795 / 1,777 visible tokens on o200k_base / cl100k_base. **The cross-model comparison is invalid.** The trial stopped before brief D. No slots were replaced.

Sol slots 03 and 05 returned identical source under the base and shorter guides. Each passed all five tasks. The source took 55 / 54 tokens. An independent native check exercised the four kernels at six lengths from zero through 65,537 and the counter on three streams including threshold equality. The base exchange used 335 / 332 tokens and the short exchange used 307 / 303. All savings in that pair came from the guide. There were no author tools or repairs. One successful pair cannot establish transfer or satisfy the [adoption criteria](adr/0058-width-teaching.md). Build and execution times were unmeasured.

### ADR-0058 · Separate setup and authoring

All six fresh sessions in the [independent trial](../bench/author/width/ready/README.md) frozen at [e5e1714](https://github.com/micksoudant/rillasm/commit/e5e1714) replied `READY` before receiving the [eight tasks](../bench/author/width/ready/task.txt). The brief included previously unissued D material. This trial stands alone. [Saved answers](../bench/author/width/ready/answers.json) and [results](../bench/author/width/ready/results.json) charge the setup and reply, assignment including guide and full source answer. Setup cost 18 / 19 tokens. Pairs below use o200k_base / cl100k_base. No author commands or repairs occurred.

| Guide | Model | Correct | Guide | Source | Total per session | Total without setup |
|---|---|---:|---:|---:|---:|---:|
| Base | Each | 8/8 | 140 / 139 | 88 / 88 | 435 / 435 | 417 / 416 |
| Short | Each | 8/8 | 112 / 110 | 88 / 88 | 407 / 406 | 389 / 387 |
| Group | GPT-6.3 Astra | 8/8 | 112 / 110 | 63 / 63 | 382 / 381 | 364 / 362 |
| Group | GPT-6.2 Sol | 7/8 | 112 / 110 | 67 / 67 | 386 / 385 | 368 / 366 |

The shorter guide and base each passed 16/16. Both models produced identical source under those two guides. The shorter guide saved 28 / 29 tokens per session, or 6.44% / 6.67% including setup. It also won without setup. Group passed 15/16. Sol used `:u8/u16` on a named signature in slot 2, task 6. This missed the perfect-accuracy requirement and raised Sol's cost to 55.14 / 55.00 tokens per correct answer versus 50.88 / 50.75 with the shorter guide.

Independent verification reproduced all six token records from the protocol text. With compiler ecdd144 all 16 base and short pairs matched in typed operations and headers. All 48 assembly comparisons matched across x86-64, AVX2 and AArch64. Replay with `python3 -B bench/author/width/ready/check.py`. ADR-0058 changes the guide only. This trial measured one typed-kernel-heavy brief per model and guide. It establishes no general ranking, build speedup or runtime gain.

## 2026-12-17 · ADR-0059 uniform unsigned widths

The [protocol](../bench/author/width/uniform/README.md) frozen at [98d69bd](https://github.com/micksoudant/rillasm/commit/98d69bd) tested a common numeric width suffix on grouped and named parameters. Each model saw one [ten-task brief](../bench/author/width/uniform/task.txt) per guide in separate sessions. [Replies](../bench/author/width/uniform/answers.json) include acknowledgements. [Costs](../bench/author/width/uniform/results.json) below are o200k_base / cl100k_base tokens. Total includes setup, acknowledgement, assignment with the guide and all submitted source. Slot 1 paid one extra token for punctuation in its acknowledgement. No author tools or repairs occurred.

| Slot | Model | Guide | Correct | Source | Total | Without setup | Total per correct line |
|---|---|---|---:|---:|---:|---:|---:|
| 1 | GPT-6.2 Sol | Uniform | 7/10 | 106 / 104 | 463 / 460 | 444 / 440 | 66.14 / 65.71 |
| 2 | GPT-6.3 Astra | Short | 7/10 | 106 / 104 | 463 / 459 | 445 / 440 | 66.14 / 65.57 |
| 3 | GPT-6.3 Astra | Uniform | 8/10 | 95 / 93 | 451 / 448 | 433 / 429 | 56.38 / 56.00 |
| 4 | GPT-6.2 Sol | Short | 10/10 | 116 / 114 | 473 / 469 | 455 / 450 | 47.30 / 46.90 |

Slot 1 omitted the required named width and prefixed both stream entries with `x.`. Slot 2 put types before three grouped declarations. Slot 3 omitted the named output and merged two parameter names into `ab`. Every rejected line failed before execution. Uniform reduced source tokens for each model but passed 15/20 against 17/20 for short. Its cost per correct answer improved for Astra and regressed for Sol. Keep the existing guide under [ADR-0059](adr/0059-uniform-widths.md).

Independent checks reproduced the counts and all eight failures. After expanding the experimental signatures, all 32 valid lines matched the corresponding slot 4 declarations in typed operations, headers and emitted assembly for portable, x86-64, AVX2 and AArch64 at ecdd144. Replay the behavioral checks with `python3 -B bench/author/width/uniform/check.py`. No timing study was performed. The brief oversampled width changes. A useful next test would isolate named examples and put only executable source on example lines to avoid suggesting leading type labels.

## 2026-12-17 · ADR-0060 final instruction holdout

The [protocol](../bench/author/width/examples/README.md) frozen at [970db12](https://github.com/micksoudant/rillasm/commit/970db12) used one new [ten-task brief](../bench/author/width/examples/task.txt) per guide and model. All six sessions acknowledged setup with `READY`. All 60 lines passed, including edits that kept unused arguments. The [raw answers](../bench/author/width/examples/answers.json) preserve slot 6’s two trailing spaces on nine lines. These changed neither token count. All six answers used 116 / 115 tokens on o200k_base / cl100k_base.

[Results](../bench/author/width/examples/results.json) were identical for GPT-6.3 Astra and GPT-6.2 Sol within each guide. Each total below covers one session including setup, acknowledgement, assignment with the complete guide and full response. No author tools or repairs occurred.

| Guide | Correct across both models | Guide tokens | Total | Without setup | Total per correct line |
|---|---:|---:|---:|---:|---:|
| Base | 20/20 | 140 / 139 | 499 / 497 | 481 / 478 | 49.9 / 49.7 |
| Short | 20/20 | 112 / 110 | 471 / 468 | 453 / 449 | 47.1 / 46.8 |
| Fenced examples | 20/20 | 103 / 102 | 462 / 460 | 444 / 441 | 46.2 / 46.0 |

The [example guide](../bench/author/width/examples/skill.md) met the [ADR-0060 criteria](adr/0060-example-guide.md). It saved 37 / 37 tokens against base and 9 / 8 against short per session, entirely through instruction savings. The test varied both layout and examples. It did not measure CLI discovery, editing grouped declarations, build time or runtime.

Independent verification reproduced all token totals and the behavioral results. At ecdd144 all 60 lines matched reference operations and headers, with 240 identical assembly comparisons across portable, x86-64, AVX2 and AArch64. A separate C caller checked slot 6’s eight library kernels at 12 lengths through 65,537 on all four routes, using QEMU for AArch64. Both stream programs passed four inputs including empty input and 131,073 zero bytes. Replay the saved responses with `python3 -B bench/author/width/examples/check.py`.

## 2026-12-17 · ADR-0061 fixed-interface edits

The [pilot](../bench/edit/README.md), [transfer](../bench/edit/transfer/README.md) and [mixed handoff](../bench/edit/mixed/README.md) each used four fresh authors, one per model and output format. GPT-6.3 Astra and GPT-6.2 Sol received the existing signatures. Full replies repeat each declaration. Keyed replies supply `NAME EXPR`, or just an expression for a single target selected with `--only`. Each transaction earns credit for all requested edits only after the whole file passes. Costs below pair o200k_base / cl100k_base. Author costs include setup, acknowledgement, prompts, examples, supplied signatures and all replies. Totals add host commands and receipts. File operations, grading, wrappers and internal reasoning are excluded.

**Pilot failed.** All four first transactions used `min` before the parser supported it. Both Sol authors copied `$` into expressions. Both of their second transactions also failed. The [pilot record](../bench/edit/results.json) charges the actual prompts, including the full repair accidentally sent to the keyed Astra author. The repair fault was injected. Neither format passed the adoption criteria. Replaying these answers with new syntax would change the experiment.

**Transfer.** A new brief clarified plain names and automatic widening. The compiler now accepted unsigned extrema. Both keyed authors passed 11/11. Sol also passed 11/11 with full declarations. The Astra full handoff returned an unrelated status. Its 23 / 23 tokens count in [the results](../bench/edit/transfer/results.json), with private text omitted. Only the second transaction and repair have paired responses for both models. Changing both instructions and grammar across different tasks prevents attribution to either change alone.

| Paired comparison | Correct per format | Author full → keyed | Total full → keyed | Total per correct edit full → keyed |
|---|---:|---:|---:|---:|
| Transfer, Sol, complete session | 11 | 440 / 437 → 344 / 341 | 508 / 505 → 418 / 415 | 46.18 / 45.91 → 38.00 / 37.73 |
| Transfer, each model, second change and repair only | 6 | 184 / 182 → 121 / 119 | 231 / 229 → 174 / 172 | 38.50 / 38.17 → 29.00 / 28.67 |
| Mixed, Astra | 6 | 259 / 259 → 230 / 230 | 280 / 280 → 251 / 251 | 46.67 / 46.67 → 41.83 / 41.83 |
| Mixed, Sol | 6 | 261 / 261 → 230 / 230 | 282 / 282 → 251 / 251 | 47.00 / 47.00 → 41.83 / 41.83 |

The transfer repair by itself cost 109 / 108 → 96 / 95 including the diagnostic and host commands. The [mixed brief](../bench/edit/mixed/first.txt) included grouped and named headers and explicitly requested extrema. All [24 edits](../bench/edit/mixed/results.json) passed. Keyed answers cost 32 tokens against 72 for Astra and 74 for Sol on either tokenizer. Total savings were 10.36% and 10.99%. Removing setup preserves the absolute savings. These samples cover fixed signatures with a host that knows the relevant file. They leave discovery, changing interfaces and open-ended debugging unmeasured.

Independent recounts matched all three records. The [grader](../bench/edit/check.py) compares headers, typed operations and assembly and runs C callers on portable, x86-64 and AVX2 output. A separate replay of the identical keyed transfer and mixed responses passed all four files through static AArch64 GCC and QEMU using the original headers and the same callers. Replay the primary study with `python3 -B bench/edit/check.py`. Retire all three packets.

A reviewer proposed requesting one header at a time. On [the five-function file](../bench/edit/transfer/start.rk) the command and output for `./rill sig start.rk` cost 7 + 56 tokens. Adding `--only distance` cost 10 + 10 on both encodings. This 63 → 20 saving measures retrieval alone.

## 2026-12-17 · ADR-0062 unsigned extrema

The [library demo](../demos/kernels.rk) now uses `clip xk:=min(x,k)`. Relative to [8b00b07](https://github.com/micksoudant/rillasm/blob/8b00b07/demos/kernels.rk), the full file dropped from 31 to 29 tokens on both encodings. Independent comparisons produced byte-identical assembly for portable, x86-64, AVX2 and AArch64. The [extrema tests](../tests/test_extrema.py) cover wrapping, malformed operands, name reuse, nesting, byte streams and AVX2 maps and sums.

A second review found redundant clamps after widening. On all four targets, `u64=min(x,255)` compiled identically to `u64=x`, `u64=min(x*x,65025)` to `u64=x*x` and `u64=max(x,255)` to `u64=255`. The tighter `min(x*x,255)` still needs the clamp. Input range and calculation width both matter. The assembly checks establish equivalence for these cases. No timing ratio is inferred.

## 2026-12-17 · ADR-0063 startup and build staging

[Isolated experiment](../bench/startup2/README.md) on 8b00b07, Ryzen 9 7940HS Linux x86-64 CPU 10, Python 3.14.10, GNU ld 2.47. [Samples](../bench/startup2/result.json) are fresh processes on a warm filesystem, 15 shuffled rounds after warmup. Times are median ± median absolute deviation in ms. The prepared column includes staging and launcher changes. It excludes the separate preparation step.

| Operation | Baseline | Staging and launcher | Prepared |
|---|---:|---:|---:|
| ROT13 build | 40.08 ± 0.99 | 33.94 ± 1.06 | 26.50 ± 0.44 |
| Eight XOR builds in one batch | 79.11 ± 2.22 | 66.54 ± 4.72 | 58.91 ± 2.69 |
| ROT13 check | 23.03 ± 1.01 | 23.03 ± 0.51 | 17.12 ± 0.87 |
| 32 checks in one batch | 26.12 ± 1.75 | 26.57 ± 1.69 | 19.30 ± 0.88 |

`./rill prepare` took 47.77 ± 0.33 ms over nine empty-cache trials and wrote 80,693 bytes of checked bytecode. At the observed medians it took seven ROT13 builds to recover this cost against the unprepared launcher. Ordinary checks showed no clear improvement. All nine binaries matched baseline hashes and independent output checks. These timings isolate compiler changes and establish no runtime benefit.

## 2026-12-17 · ADR-0064 byte energy

The [five-token program](../demos/energy.rk) `u64=x*x` sums squared input bytes modulo 2⁶⁴. The [first comparison](../bench/energy/README.md) used the 8b00b07 launcher and overlaid only the SSE2 reduction. This keeps the startup optimization separate. All timing rows below use a Ryzen 9 7940HS, Linux x86-64 CPU 4, GCC 16.2.1, rustc 1.100.1 and Go 1.27.5. Times are median ± median absolute deviation.

Across [two](../bench/energy/loops.json) [runs](../bench/energy/loops-repeat.json) of 27 kernel samples per size, 64 KiB calls went from 6,258.41 ± 21.52 to 1,315.36 ± 6.26 ns and from 6,241.85 ± 23.17 to 1,314.54 ± 7.95 ns. Object text fell from 645 to 446 bytes. SSE2 lost to GCC at 8 and 16 bytes in the first run and at 0 and 1 byte in the repeat. A larger loop saved about 1% at 64 KiB but cost 152 additional bytes and lost on several small inputs.

[Complete programs](../bench/energy/streams.json) and [repeat](../bench/energy/streams-repeat.json) include nine timed builds and 15 executions per size after warmup. Runs below read 64 MiB + 37 bytes from a regular file and include process launch, I/O and exit. Builds and runs are in ms. Source counts cover complete files including I/O where written explicitly. RillASM supplies a driver. The counts measure source size only.

| Program | Source tokens | Build | Run | Repeat run |
|---|---:|---:|---:|---:|
| RillASM via GCC | 5 / 5 | 81.104 ± 0.535 | 11.442 ± 0.083 | 11.455 ± 0.125 |
| RillASM SSE2 | 5 / 5 | 33.126 ± 0.451 | 5.558 ± 0.082 | 5.531 ± 0.035 |
| Rust | 129 / 127 | 103.953 ± 0.984 | 19.948 ± 0.143 | 20.049 ± 0.127 |
| Rust SSE2 | 461 / 460 | 120.180 ± 0.647 | 6.012 ± 0.179 | 5.871 ± 0.136 |
| Go | 124 / 122 | 91.037 ± 0.694 | 33.306 ± 0.367 | 33.272 ± 0.223 |
| Go unrolled | 262 / 261 | 92.938 ± 1.344 | 24.824 ± 0.090 | 24.900 ± 0.179 |

The default SSE2 program was 2.06–2.07× as fast as its predecessor, 1.06–1.08× as fast as the hand-vectorized Rust implementation and 4.47–4.50× as fast as unrolled Go on the largest input. Different drivers and linking policies contribute. Every timed program had to match the byte histogram oracle. The [guard tests](../tests/test_energy.py) cover both ends of a buffer, partial vectors and maximum-value streams beyond a 32-bit total. Verify the input digests, output totals, object sizes, token counts and timing statistics with `python3 -B bench/energy/verify.py`. Repeat on other machines before generalizing.

### Opt-in AVX2 on the same program

The [AVX2 experiment](../bench/energy/avx/README.md) kept the source and launcher fixed, changed the target and added a [Rust AVX2 implementation](../bench/energy/avx/avx.rs) at 476 / 475 source tokens. Use the SSE2 control from [these trials](../bench/energy/avx/result.json) and [their repeat](../bench/energy/avx/repeat.json). The 64 KiB kernel took 708.94 ± 3.11 and 731.66 ± 6.54 ns with AVX2, 1.83× as fast as SSE2 in both runs of 24 samples. AVX2 lost on 31-byte inputs. Increasing the unroll factor from four to eight saved under 1% at 64 KiB, increased text size from 498 to 699 bytes and lost at 257 bytes and 4 KiB.

| Same-trial program | Build ms | Run ms, 64 MiB + 37 bytes | Repeat run ms |
|---|---:|---:|---:|
| RillASM SSE2 | 33.087 ± 0.438 | 5.681 ± 0.061 | 6.219 ± 0.350 |
| RillASM AVX2 | 33.264 ± 0.500 | 5.043 ± 0.122 | 5.198 ± 0.087 |
| RillASM via GCC AVX2 | 81.997 ± 0.989 | 10.099 ± 0.178 | 10.140 ± 0.171 |
| Rust AVX2 | 122.771 ± 0.938 | 5.558 ± 0.177 | 5.722 ± 0.167 |

The AVX2 executable was 1.13–1.20× as fast as the SSE2 executable and 1.10× as fast as the Rust AVX2 executable. Build times for the two direct targets were within the measured spread. These trials used nine builds and 15 runs per input size after warmup. There was no Go AVX2 control. A separate rerun of the five energy tests passed, including 2,592 guard-page cases for each of SSE2 and the four AVX2 unroll factors. Both archived timing checks passed. Run `python3 -B bench/energy/avx/check.py` after checking the SSE2 results.

## 2026-12-17 · Final integration check

All 56 unit tests passed, including AArch64 replay. The [full compiler repeat](../bench/startup2/repeat.json) matched every executable hash in the first startup study. Median ± MAD times in ms for the unprepared baseline, revised checkout and prepared checkout were 35.43 ± 0.97 → 28.90 ± 0.82 → 23.22 ± 0.39 for ROT13 builds and 18.92 ± 0.16 → 19.36 ± 0.22 → 13.97 ± 0.25 for checks. Preparation cost 41.54 ± 0.39 ms once. Run `python3 -B bench/startup2/verify.py` to recompute the statistics and compare compiler hashes. The [guide replay](../bench/author/width/examples/verify.py) still matched all 60 earlier declarations on four targets.

## 2026-12-17 · ADR-0065 design review

The [mixed export probe](../bench/review/README.md) at `ac549d5` added an unused `dot xy=x*y` beside `u64=x*x` (5 → 10 source tokens on both encodings). The compiler then lost the direct square reduction on both targets. The [samples](../bench/review/result.json) use a shared C caller, Ryzen 9 7940HS CPU 4, Linux x86-64 and GCC 16.2.1. Each row gives the median ± MAD of 12 batches in ns per 64 KiB call.

| Target and run | Alone | With dot | Mixed / alone |
|---|---:|---:|---:|
| x86-64 | 2,164 ± 213 | 8,652 ± 131 | 4.00× |
| x86-64 repeat | 1,449 ± 55 | 6,763 ± 101 | 4.67× |
| AVX2 | 1,206 ± 24 | 6,181 ± 160 | 5.13× |
| AVX2 repeat | 770 ± 14 | 5,343 ± 43 | 6.93× |

Compare within each run. Absolute timings varied and the mixed version sometimes won on tiny inputs. Independent checks reproduced all four assembly hashes, both tokenizer counts and every reported median and MAD. All four executables returned the expected sums on empty, single-byte, 65,792-byte patterned and 131,073-byte all-255 inputs. Build times, whole-program timings and peers were unmeasured.

For a separate rescale and energy example, the flat expression plus build command costs 29 / 29 tokens. The hypothetical local binding costs 24 / 25 with its command and the hypothetical two-file build costs 25 / 25 including both sources. These are counts of proposed strings only. Teaching, file discovery, correct generation and repair still need paired trials.

## 2026-12-17 · ADR-0066 post-release game

The [pirate crew demo](demos/PIRATE_CREW.md) is a design for after the next release. First test recruitment and sailing without AI. Character generation with a local model and ship purchases and customization come later. No implementation or measurements yet.

## 2026-12-17 · ADR-0067 mixed-export prerelease check

The [follow-up](../bench/review/after.py) compares the [original mixed file](../bench/review/README.md) on ac549d5 and the prerelease, alongside the prerelease's single-function program. The mixed source remains 10 tokens and the single function 5 on both encodings. Each target shares one [C caller](../bench/energy/caller.c) across the three builds. Both mixed objects export the dot product and energy. Only energy is timed. The archived and standalone assembly hashes matched the original probe. The new mixed and standalone energy symbols had identical machine bytes, 398 bytes on x86-64 and 450 on AVX2, excluding surrounding sections and alignment.

[Raw samples and hashes](../bench/review/after.json) on Linux, Ryzen 9 7940HS CPU 4, GCC 16.2.1. Median ± MAD in ns per 64 KiB call. Each run checks two patterns at 551 lengths, warms once per size and rotates through nine batches per arm. The repeat reverses link and rotation order.

| Target | Old mixed | New mixed | Alone | Old mixed / new mixed |
|---|---:|---:|---:|---:|
| x86-64 | 7,990 ± 143 | 1,770 ± 162 | 1,887 ± 126 | 4.51× |
| Repeat | 8,187 ± 166 | 1,695 ± 63 | 1,865 ± 304 | 4.83× |
| AVX2 | 6,255 ± 150 | 925 ± 60 | 932 ± 37 | 6.77× |
| Repeat | 5,934 ± 64 | 908 ± 59 | 944 ± 28 | 6.53× |

Timing varied even for identical code. Some short calls regressed, including zero bytes on AVX2 in both runs. Nine fresh builds per arm after warmup took 146.43 ± 3.11 → 133.43 ± 3.91 ms for the mixed x86-64 file and 144.24 ± 6.50 → 57.04 ± 2.00 ms for mixed AVX2. The corresponding standalone builds took 56.07 ± 2.19 and 54.66 ± 2.42 ms. Every build passed a 65,792-byte stream check outside the timer. AVX2 can emit both functions directly while the x86-64 dot product still needs GCC. No end-to-end execution timing, peer or agent comparison was made.

Replay with Git history, GNU binutils, GCC and an AVX2 Linux host using `taskset -c 4 python3 -B bench/review/after.py` from the measured checkout. Use an available CPU and an executable temporary directory. The script prints fresh JSON to stdout.

## 2026-12-17 · ADR-0070 headless voyage control

The [native replay](../demos/berth/replay.c) ran the [voyage prototype](../demos/berth/voyage.c) with the [two kernels](../demos/berth/tides.rk) compiled by [2.0.0-alpha.1](https://github.com/micksoudant/rillasm/tree/863b330d346f355ec26bf73790126e4b23b0fdcc). The compiler came from a Git archive of that revision. The game inputs are from the following development cycle. Routing uses one three-lane call per recalculation. Combat resolves two lanes per exchange. The [trace](../demos/berth/trace.json) includes 88 routing and 206 damage calls, 20 distinct argument records overall. A separate scalar check verified all 676 lane results by subtracting one for a matching skill bit or taking the positive part of attack minus guard.

| Source or generated text | Bytes | o200k_base | cl100k_base |
|---|---:|---:|---:|
| `tides.rk` | 110 | 42 | 41 |
| `voyage.c` and `voyage.h` | 6,097 | 2,113 | 2,103 |
| `replay.c` | 2,143 | 631 | 627 |
| Alpha 1 emitted C and header | 1,042 | 354 | 354 |

Counts use js-tiktoken 1.0.21, summed per complete file. The C host owns state, encounters, ability rules and tracing. The two RillASM maps alone do not describe the game. These are source counts, with no agent authoring, graphics or player measurements.

On Linux x86-64, GCC 16.2.1, the alpha's portable, x86-64 and AVX2 assembly objects had 477, 477 and 813 text bytes respectively by GNU `size`. The AArch64 object had 436 text bytes. All four replay executables, including static AArch64 under QEMU 11.1.4, and an additional GCC undefined-behavior sanitizer build using emitted C reproduced the trace exactly. The SHA-256 of their identical newline-delimited stdout was `494cd27882b7cbb98c26ed457d1a87fa8cda85418be2f4ec98e2b7c34e9c4071`. The stored JSON uses array formatting, so compare parsed rows. With `RILL` pointing to the archived launcher and an empty working directory containing copies of the game sources, reproduce the AVX2 control on a compatible CPU with

```sh
"$RILL" header tides.rk -o tides.h
"$RILL" asm tides.rk --target avx2 -o tides.s
gcc -O2 -Wall -Wextra -Werror -DTRACE voyage.c replay.c tides.s -o replay
./replay | sha256sum
```

An independent WebAssembly control compiled alpha 1 emitted C with Clang 22.1.8 using `--target=wasm32 -ffreestanding -Oz -nostdlib`, no entry, stripped symbols and explicit exports. The two-kernel module occupied 255 bytes. Under Node 26.15.0 it matched the 294 calls, all eight skill masks and 100 unsigned boundary pairs. The game's two berths only produced masks 0 through 6. A separate one-off differential check compared a combined C host and kernel module against the native AVX2 host across 500 seeded random action sequences. All 13,600 checkpoints matched on acceptance and the full 160-byte state, including rejected inputs. Shared host code can still share logic errors. These checks cover arithmetic and replay consistency. They establish no frame rate, subjective gameplay quality, build speed or Rust and Go comparison.

## 2026-12-17 · ADR-0070 alpha 2 results

The [AVX2 experiment](../bench/berth/README.md) replayed the prototype's 294 calls on a Ryzen 9 7940HS, Linux x86-64, CPU 6. Times are ns per call, median ± median absolute deviation across six link orders. The arithmetic rewrites alone slowed both recorded workloads. Adding bounded two- and three-element paths improved both, with a cost at four elements.

| Input | Alpha 1 | Alpha 2 | Orders favoring alpha 2 |
|---|---:|---:|---:|
| Three routes | 2.803 ± 0.245 | 1.830 ± 0.178 | 6/6 |
| Two damage values | 2.114 ± 0.140 | 1.729 ± 0.022 | 6/6 |
| Four routes | 1.965 ± 0.010 | 2.203 ± 0.017 | 0/6 |
| Four damage values | 1.881 ± 0.343 | 2.170 ± 0.165 | 2/6 |

The [object builds](../bench/berth/objects.json) took 39.54 ± 2.91 ms for alpha 1 assembly plus GNU as and 48.50 ± 2.49 ms for alpha 2 `obj` across 12 rotating trials. Native objects shrank from 1,632 to 1,560 bytes. A standalone 509-byte WebAssembly module took 130.24 ± 8.17 ms with Clang 22.1.8. Both the command sequence and compiler changed.

## 2026-12-17 · ADR-0071–0073 independent game and fixed-count calls

The [builder](adr/0071-independent-game.md) received the [brief](../bench/agent-game/brief.md), [alpha 2 skill files](https://github.com/micksoudant/rillasm/tree/85cadf1/skills/rillasm) and compiler. Its first check accepted all three [rules](../demos/last-berth/rules.rk). Each call passes count one. The host owns the voyage state, random generation, rendering and input. Counts use js-tiktoken 1.0.21 on each complete UTF-8 file. The game rows cover the [first playable game](https://github.com/micksoudant/rillasm/tree/e0ae0a2c33f44ec972c07b9c5ff3f6ec7ea11738/demos/last-berth) as measured at the 23:16 audit, before integration fixes. The [benchmark](../bench/agent-game/result.json) pins the hashes of both simulation inputs.

| Material | Bytes | o200k_base | cl100k_base |
|---|---:|---:|---:|
| Product brief | 11,712 | 2,342 | 2,359 |
| Core skill | 264 | 103 | 102 |
| Host supplement | 407 | 134 | 131 |
| Optional edit supplement | 244 | 74 | 74 |
| RillASM fares, damage and healing (`rules.rk`) | 159 | 60 | 60 |
| C simulation (`voyage.h`) | 9,543 | 3,031 | 3,064 |
| Shared C artwork (`art.h`, before review) | 23,003 | 9,746 | 9,742 |

The table measures available material and selected sources. It excludes evolving UI and platform glue (`ui.h`, `linux.c`, `sea.c`, `shell.html`), tests, scripts, generated output, tool traffic and retries. The builder reported missing bitwise precedence guidance. The [revised supplement](adr/0072-inline.md) cost 178/176 tokens at ed97bab. Its effect on new builders remains untested.

The [turn-based replay benchmark](../bench/agent-game/measure.py) compared ordinary objects with `header --inline` on the same compiler, after the frozen builder trial began. The [12 alternating builds per mode](../bench/agent-game/result.json) used Linux x86-64, Ryzen 9 7940HS CPU 4 and GCC 16.2.1 at `-O3`. Each timed run simulated 900,000 seeded journeys across two winning scripts and one defeat. Values show median ± median absolute deviation.

| Native replay | Separate object | Inline header |
|---|---:|---:|
| Build including C host and link, ms | 238.04 ± 13.24 | 159.28 ± 5.71 |
| Simulation, ns per journey | 163.04 ± 2.17 | 120.48 ± 2.16 |
| GNU size text bytes | 8,296 | 6,754 |

Both modes reproduced the [trace](../bench/agent-game/calls.csv), checksum 1029527307 and [263,361 scalar checks](../bench/agent-game/oracle.c) per mode including 24 route controls. The [324 route cases](../bench/agent-game/routes.c) yielded 144 early wins, 144 last-watch wins and 36 rescue detours one watch short. The measured 1.35× simulation speedup excludes rendering, input and browser execution. No matched Rust or Go game, human enjoyment study or repeat builder trial was measured.

## 2026-12-17 · ADR-0074 live sailing and watercolor

The same independent builder continued with the alpha 2 kit. The revised [game](../demos/last-berth/) added helm control, combat at 60 simulation ticks per second, deck movement, conversations and watercolor rendering. The C host handles these systems. This was a scope revision within one session. The earlier turn-based timings apply only to the [archived simulation](../bench/agent-game/voyage.h).

| RillASM source, counted per file with js-tiktoken 1.0.21 | Bytes | o200k_base | cl100k_base |
|---|---:|---:|---:|
| Builder's unchanged [fare, strike and mend](../demos/last-berth/rules.rk) | 159 | 60 | 60 |
| Integrator's [packed pigment blend](../demos/last-berth/pigment.rk) added after submission | 83 | 41 | 41 |

The builder's optional direct assembly probes failed on the default and baseline x86-64 targets. Explicit AVX2 succeeded. No expression changes were required. A separate trace of 142 calls during play matched independent arithmetic for 118 fares, 23 strikes and one heal. The builder kept the default native assembly because direct AVX2 took 49% longer in the synthetic single-lane loop.

### Builder's submission before pigment integration

One Linux build took 2.746 s and one offline page build took 0.715 s. The table shows median [minimum–maximum] in ms on one host, from five alternating samples per native mode and three Chromium samples. Both workload checksums matched across all three builds.

| Workload | Linux default | Linux direct AVX2 | Chromium Wasm |
|---|---:|---:|---:|
| One million scalar rule triples | 4.826 [4.712–5.345] | 7.167 [6.806–7.391] | 7 [7–12] |
| 1,000 live replays with state hashing | 63.984 [63.596–66.347] | 64.429 [62.281–71.186] | 108 [107–110] |
| Warm battle frame with simulation | 17.782 [17.071–18.753] | 17.952 [17.023–19.786] | 18.57 [18.39–18.62] |

Before the watercolor revision, warm frame medians were 8.484 ms on default Linux and 7.16 ms in Chromium. The artwork changed the workload. Native timing excluded SDL presentation and Chromium used a Canvas readback. Neither measures displayed frame rate. See [integrated renderer measurements](../bench/helm/README.md) for the later build.

### Correctness and review

The builder fixed stale frames in reduced motion, corrected deck hit targets in the test harness and adjusted scripted shots for impact and reload times. The native suite won on 10,000 seeds with each spell. All 48 directed route and mask cases passed. A controller choosing helm and weapons every 1.25 seconds against the rival won 278 times and sank 222 times, with zero unfinished fights or replay differences. These results characterize the controller only. Offline Chromium matched 35 native replay cases. ASan and UBSan covered the C host with leak detection disabled. Assembly remained outside sanitizer instrumentation.

The integrated native suite and 16 [SDL scenarios](../demos/last-berth/native-test) passed. The [pigment oracle](../demos/last-berth/oracle.h) checked 65,536 inputs against separate channel calculations on both targets. Across 1,536 duels spanning 1,848,994 ticks, [native fragments](../bench/helm/compare.c) matched the [embedded Wasm](../bench/helm/compare.cjs) on state hashes and available weapons at 55,468 checkpoints. Shared simulation logic can reproduce the same mistake on both targets. Human playtesting and independent hardware replication remain open.

## 2026-12-17 · ADR-0075 native watercolor row workers

The [native renderer](../demos/last-berth/rows.h) splits sky, paper and wash passes between the caller and up to three SDL workers. The RillASM rules and mixer stay unchanged. [Raw samples and checks](../bench/helm/rows.json) cover six rounds on Linux x86-64, Ryzen 9 7940HS. Each round launched three fresh `--bench` processes, one at a time. All six orders ran once. Serial uses the tuned binary with `BERTH_SERIAL=1`. The table shows median [minimum–maximum] wall time in ms.

| Workload | Previous build | Tuned default | Tuned serial |
|---|---:|---:|---:|
| One million scalar rule triples | 3.020 [3.004–3.313] | 3.055 [2.974–3.393] | 3.080 [3.021–3.129] |
| 1,000 live replays and hashes | 64.03 [63.27–66.14] | 65.24 [62.81–69.21] | 65.74 [63.16–68.56] |
| First battle frame | 180.26 [173.38–193.81] | 79.25 [72.45–91.11] | 180.92 [172.60–194.37] |
| Warm battle frame, 100 per sample | 18.69 [17.60–19.19] | 13.38 [12.39–13.97] | 18.43 [17.64–20.01] |

The tuned default rendered the first battle frame 2.27× and warm frames 1.40× as fast as the previous build. Both non-rendering medians rose slightly with overlapping ranges. All 18 processes returned checksums 31557651 and 2763998053. The host ran other work without CPU pinning. One-minute load averages at the start and end were 3.74 and 5.70. Frame timers exclude worker creation and SDL presentation. These results establish neither displayed frame rate nor browser performance.

At 1280 × 720 and 960 × 540, all three modes produced identical PNGs and decoded RGB pixels for seven seed 7 views covering the title, chart, sea, deck, combat, full-hull conversation and return to the chart. Each of the 42 captured states matched its replay. Some visual changes leave the simulation hash unchanged, so the pixel comparison checks additional behavior. The snapshots sample particular frames and cannot exclude every timing-dependent defect.

## 2026-12-18 · ADR-0076 application syntax and the live game port

### Two blind missions

Two agents used the draft application guide. The ship simulation passed on the first attempt. The brush program needed one correction to its `.rk` declaration. The [revised guide](../skills/rillasm/APP.md) includes a complete kernel example and requires braces around range bodies. Its cost rose from 289/288 to 308/306 and then 325/323 tokens on o200k_base/cl100k_base. No fresh trial has measured whether that extra guidance reduces retries.

The current checker rejects the original unbraced loops in both submissions. The [updated samples](../bench/application/trials/) passed `rill app` after adding braces. Ship source grew from 178/178 to 181/181 tokens. Brush source including its corrected 14/14-token kernel grew from 106/105 to 107/106. These are final source counts. They exclude prompts, failed attempts, tool traffic and testing. Neither agent independently ported the entire game.

### What changed the token count?

The [source counter](../bench/application/tokens.cjs) uses js-tiktoken 1.0.21 per file. It compares game logic, rendering and the browser-facing API with the [four application files](../demos/last-berth/app/). Both columns include the same 101/101 tokens of `.rk` rules and pigment code. Compact removes comments and optional spaces while preserving nonempty lines. Joined also removes eligible line breaks. These lexical controls check token boundaries, without compiling each reformatted variant.

| Form | C control, o200k / cl100k | Application, o200k / cl100k | Token reduction |
|---|---:|---:|---:|
| As authored | 38,718 / 38,832 | 27,775 / 27,688 | 28.26% / 28.70% |
| Compact | 28,693 / 28,602 | 27,775 / 27,688 | 3.20% / 3.20% |
| Joined | 28,301 / 28,195 | 27,381 / 27,271 | 3.25% / 3.28% |

Formatting explains most of the gap. The shared C host inventory adds 4,157/4,138 tokens across `linux.c`, `format.h`, `rows.h` and the prefix of `sea.c`. The table excludes that inventory, browser shell, build scripts, tests and generated code.

### Linux performance and parity before final review

The [runner](../bench/application/measure.py) alternated the order of six build pairs. The [samples](../bench/application/result.json) show median [minimum–maximum] in ms except for text size. The control builds C with inline RillASM headers. The port uses `rill app` to emit C, compiles with `-fwrapv`, writes assembly and links in a separate step. Both builds include the native host. These timings combine frontend, compiler, host and linkage costs.

| Workload | C with inline kernels | RillASM application |
|---|---:|---:|
| Full Linux build | 3,150.72 [2,873.23–3,358.63] | 3,388.46 [3,047.01–3,637.76] |
| One million scalar rule triples | 3.021 [2.948–3.114] | 2.509 [2.458–2.700] |
| 1,000 live replays and hashes | 64.93 [63.07–72.75] | 63.93 [62.04–66.22] |
| First battle frame | 78.34 [74.37–80.59] | 74.56 [71.00–78.66] |
| Warm battle frame, 100 per sample | 13.08 [11.96–13.43] | 13.41 [11.69–13.93] |
| GNU size text bytes, constant | 198,484 | 203,020 |

The application ran the scalar loop 1.20× as fast, winning all six pairs. Median build time grew 7.55% and text size grew 2.29%. Replay and frame ranges overlap. The application won three replay pairs and two warm frame pairs. All twelve runs matched checksums 31557651 and 2763998053. The first pair produced matching native test logs and 16 byte-identical PNGs. This checks selected Linux scenarios and excludes display presentation. Browser timings, peer language comparisons and total agent effort remain unmeasured here.

### Alpha 3 after final review

On Linux x86-64, Ryzen 9 7940HS and GCC 16.2.1, the [repeat](../bench/application/result-final.json) includes the external-call guard and range fixes. Same units and protocol as above. CPU scheduling was uncontrolled.

| Workload | Inline C | Application |
|---|---:|---:|
| Build | 2556.98 [2532.33–2633.00] | 2865.37 [2831.96–2916.34] |
| Scalar rules | 2.927 [2.914–3.033] | 2.423 [2.385–2.785] |
| Replays | 62.60 [61.47–63.52] | 70.23 [62.18–71.10] |
| First render | 68.43 [67.18–73.74] | 68.17 [67.14–71.61] |
| Warm render | 11.02 [10.96–12.05] | 11.37 [11.14–12.83] |
| Text bytes | 198,484 | 201,246 |

Scalar throughput rose 1.21×. Median build, replay and warm render times rose 12.1%, 12.2% and 3.2%. All six pairs favored the control on build and warm render. Five favored it on replay. The first pair reproduced all 16 PNGs and native logs. The replay slowdown warrants investigation. Treat none of these numbers as a whole-language speedup.

88 tests passed. GCC address, undefined behavior and float conversion sanitizers passed the native self-test and a seed 17 ending with leak detection disabled. Offline Chromium matched 35 native states. The independent combat comparison matched 55,468 checkpoints over 1,536 duels with Clang 22.1.8 on the WebAssembly side. No Archipolia performance claims yet.

### Alpha 4 application checks and Linux game

With [ADR-0078](adr/0078-faster-checks.md), median check time fell 53.1% across [12 alternating pairs](../bench/application/check.json) of fresh processes. Alpha 3 took 292.64 [285.57–298.01] ms and alpha 4 took 137.17 [132.68–139.59] ms. Both emitted identical C.

The [six game pairs](../bench/application/result-4.json) include the Linux host's use of standard library optimizations. Times are median [minimum–maximum] in ms on Linux x86-64, Ryzen 9 7940HS and GCC 16.2.1. Some test work overlapped on this noisy shared machine. Compare within each paired experiment only. Separate game runs cannot establish a trend across releases.

| Workload | Inline C | Application |
|---|---:|---:|
| Build | 2848.13 [2574.77–3083.05] | 3115.22 [3057.72–3310.25] |
| Scalar rules | 2.970 [2.905–3.232] | 2.487 [2.432–2.544] |
| Replays | 62.67 [60.40–66.22] | 65.03 [62.37–74.40] |
| First render | 73.39 [68.00–76.32] | 74.29 [72.88–110.68] |
| Warm render | 12.16 [11.12–13.50] | 12.77 [12.49–13.40] |
| Text bytes, constant | 198,484 | 203,244 |

The application took 16.3% less time for scalar rules. Median build, replay, first render and warm render times were 9.4%, 3.8%, 1.2% and 5.0% higher respectively. Text size grew 2.4%.

89 tests passed. The first pair matched native logs and all 16 PNGs byte for byte. Offline Chromium matched 35 native states. The independent combat comparison matched 55,468 checkpoints.

## 2026-12-18 · ADR-0079 alpha 5 builds, application context and unsigned clamp

### Archipolia 0.9.2 builds

The [build samples](../bench/alpha5/build.json) cover source generation, native and Wasm compilation, host and replay links and browser packaging. Four rounds rotated the first four modes on a noisy shared Ryzen 9 7940HS. Each round ended with a separate preparation build and a timed unchanged rebuild using private receipts for both targets. Times are wall seconds, median [minimum–maximum]. The game sources are private.

| Mode | Native compilation | Full build (s) |
|---|---|---:|
| Alpha 4 `double` | Separate object and assembly compiles | 19.420 [10.257–21.918] |
| Alpha 4 `single` | Game workaround, assemble emitted assembly | 10.431 [7.445–13.383] |
| Alpha 5 `pair` | Object with `--save-asm` | 12.878 [10.835–13.407] |
| Alpha 5 `dev` | Same pair, `--dev` on both targets | 5.353 [4.232–6.911] |
| Alpha 5 `reuse` | Release pair with `--reuse` hits on both targets | 1.630 [1.225–2.063] |

The paired release median fell 33.7% against the original build but rose 23.5% against the game's workaround. The workaround won all four rounds against `pair`. Development builds took 58.4% less time than `pair` at reduced optimization. Unchanged rebuilds took 87.3% less, with unchanged modification times for both objects and native assembly. That comparison favors warm inputs and says little about edits that invalidate receipts. These measurements do not establish game runtime performance.

All release modes reproduced the baseline SHA-256 hashes for native assembly, object, game executable, replay executable, linked Wasm and browser bundle. Release and development each passed 111 paired checks. Native and Wasm agreed on 1,003,800 state values over 450,248 ticks. The 16 vertex and uniform samples also matched across targets and produced the same combined SHA-256 across modes. This checks selected rendering inputs, leaving rasterization untested. A separate run passed 43 application tests covering builds, CLI behavior, context, diagnostics and language features.

### How much context did agents need?

On frozen Archipolia 0.8.7, `rill app context` returned 1,692 o200k_base tokens for `camera look helmCamera` and 4,741 for `person sleeve carvings grip wheelPoint`. The game's name-based prototype used 1,661 and 4,640 respectively. The CLI included more context for globals and types. The handwritten application cost 38,680 tokens and the three files relevant to grip cost 13,663.

Two fresh agents each replaced the same four designated crew functions, one with a query result and one with the whole source file. Each cell gives o200k_base / cl100k_base tokens counted separately with js-tiktoken.

| Input supplied | Source context | Shared guide | Answer |
|---|---:|---:|---:|
| Context query | 119 / 126 | 325 / 323 | 81 / 84 |
| Whole `sea.ra` | 10,058 / 10,027 | 325 / 323 | 84 / 87 |

Both first submissions passed 343 input combinations on native and Wasm, including negative values and signed 32-bit extremes. The harness tied two inputs together. The smaller packet preserved enough information for this task. With one agent per condition and no accounting for prompts, commands or other overhead, the trial cannot estimate overall agent savings or reliability.

### Baseline x86-64 unsigned clamp

The [runner](../bench/alpha5/extrema.py) changed only the `clip` object between the two RillASM builds. It reused the [peer callers](../bench/peers/arrays/) and checked output against unsigned minimum. The [first run](../bench/alpha5/clip.json) and [repeat](../bench/alpha5/clip-repeat.json) used System V x86-64 on logical CPU 6 of the shared Ryzen, GCC 16.2.1, rustc 1.100.1 and Go 1.27.5. Each run shuffled five rounds of fresh processes. Each cell is the median of five process medians, seven timed samples per process and size after warmup.

| Elements per call | Run | Direct SSE2 | RillASM via GCC | Rust | Go |
|---|---|---:|---:|---:|---:|
| 4,096 (ns) | First | 457.2 | 599.6 | 487.0 | 2,486.0 |
| 4,096 (ns) | Repeat | 683.3 | 840.5 | 762.2 | 3,790.8 |
| 1,048,579 (µs) | First | 256.1 | 195.7 | 274.8 | 627.9 |
| 1,048,579 (µs) | Repeat | 235.6 | 280.2 | 275.5 | 923.2 |

Direct code used 307 text bytes against GCC's 309. It took 23.7% and 18.7% less time than GCC at 4,096 elements. At the larger size it took 30.8% more time in the first run and 15.9% less in the repeat. The reversal and substantial variation despite pinning leave the large-array result unresolved. Go used its own caller. These figures apply to one kernel and do not predict frame time.

### Alpha 5 repeat and release checks

The [repeat](../bench/alpha5/repeat.json) pinned the same game builds to logical CPU 6. Four builds per method gave elapsed median [min–max] seconds of 12.689 [12.177–13.021] for the pair and 11.961 [6.881–13.615] for the existing workaround. Child CPU seconds were 12.482 [11.981–12.757] and 11.759 [6.815–13.364]. The paired median still cost 6.1% more elapsed time. The ranges overlap. The four subsequent unchanged hits took 2.118 [1.876–2.176] elapsed and 2.043 [1.778–2.101] child CPU seconds. The first receipt preparation is excluded. A sub-second full game rebuild remains open.

The four-way check of native and WebAssembly across release and development modes hashed the vertex count, 32-byte vertex records and 40 float uniforms for four frames in each of chase, helm, light helm and deck views after ten warmups with seed 47. All four hashes were `83071a8b41166fbe4f13bf53f7a8cff1074069c9a00d51285cd1eef02c76bea1`. The private game's release assembly, native game and standalone HTML also matched the original 0.9.2 archive. This is data parity before rasterization.

An independent early GCC probe compared O1 with O3 on the same game source. Median native compilation fell from 3.80 to 1.23 seconds over three samples, while CPU geometry in the helm view grew from 3.09 to 4.87 ms per frame. A separate local experiment enabling standard library builtins and relaxing math errno assumptions had mixed geometry results. Keep full optimization and the existing import contract by default.

The revised [application skill](../skills/rillasm/APP.md) costs 322/320 tokens, down from 325/323. A third fresh agent used just this guide and `app symbols` to add a timer function to two unseen files, emitting an object and assembly in one command on the first attempt. A separate native caller verified zero and negative steps, eight timers, signed extremes, expiration and repeated ticks. This trial had no control arm. The request for array length support is queued for measurement.

After restoring the AVX2 diagnostic hint, all 120 repository tests passed. `python3 -B bench/peers/verify.py` verified historical samples and unchanged default output. Review, trials and benchmarks used local copies. No isolated game kit upgrade was made.

## 2026-12-18 · ADR-0080 alpha 6 builds, diagnostics and queries

### Archipolia 0.9.2

The [build experiments](../bench/alpha6/README.md) compare alpha 5's separate native and WebAssembly invocations with alpha 6's `--also-wasm`. Both saved native assembly, generated assets, linked the game, replay tool and WebAssembly module, and packaged the browser build. Each series used five alternating pairs per mode on logical CPUs 4 and 6 of a busy shared host. The repeat reversed the pair order. Each series excludes two preparation builds. Times are median [min–max] seconds.

| Series and mode | Alpha 5 elapsed | Alpha 6 elapsed | Alpha 5 child CPU | Alpha 6 child CPU |
|---|---:|---:|---:|---:|
| First, uncached | 11.018 [10.542–12.175] | 6.842 [5.359–8.280] | 10.780 [10.385–12.035] | 9.108 [6.932–10.505] |
| Repeat, uncached | 10.104 [7.836–13.046] | 8.267 [5.043–10.023] | 9.860 [7.729–12.759] | 10.918 [6.655–12.590] |
| First, receipt hits | 1.116 [1.100–1.121] | 1.018 [0.972–1.065] | 1.094 [1.083–1.100] | 1.002 [0.956–1.047] |
| Repeat, receipt hits | 1.873 [1.751–1.968] | 1.845 [1.773–1.916] | 1.807 [1.681–1.868] | 1.707 [1.653–1.816] |

Alpha 6 finished sooner in all ten uncached pairs. Median elapsed time fell 37.9% in the [first series](../bench/alpha6/build.txt) and 18.2% in the [repeat](../bench/alpha6/repeat.txt). Median child CPU time fell 15.5% then rose 10.7%. Parallel compilation and variable load make CPU savings uncertain. Receipt hits were faster in five pairs then two. Both objects and native assembly kept their modification times on every hit. Every build matched all six baseline artifact hashes.

A [separate control](../bench/alpha6/parallel.txt) ran the two alpha 5 processes concurrently. Across four uncached pairs, elapsed time was 9.527 [9.227–10.115] s for parallel alpha 5 and 10.702 [9.862–12.237] s for paired alpha 6. Child CPU time was 12.719 [12.028–13.118] and 12.550 [12.435–12.920] s respectively. Alpha 6 lost all four elapsed comparisons, with a 12.3% higher median. The experiment does not isolate a cause. Keep existing parallel builds for speed pending replication.

The private game passed 111 checks and the wheel test. Native and WebAssembly agreed on 1,003,800 state values over 450,248 ticks. Full vertex and uniform hashes matched over 16 frames. Rasterization and frame times remain unmeasured.

### Source queries

Ten alternating pairs on Archipolia 0.8.7 measured in-process wall time with source already loaded, excluding CLI startup and file I/O. On the unpinned shared host, camera fell from 67.60 [65.4–71.8] to 62.65 [60.5–64.7] ms and grip from 67.95 [67.0–70.4] to 63.20 [62.0–64.1] ms after skipping unrequested bodies during source extraction. The parser still visits every declaration.

Camera, grip and the 0.9.2 crew query stayed byte-identical at 1,692, 4,741 and 119 o200k_base tokens respectively. JSON symbol lists and combined all-target results matched for 330 and 348 declarations. For `enum{A=10,B,C=A+1,D=2} f():i32=D;` in `a.ra`, printing the shared enum once cut `context C D` from 57 to 20 tokens. This synthetic case gives no estimate of agent savings.

One fresh agent received the checkout application guide, two source files and compiler access. The first draft of `due.ra` compiled to native object, assembly and WebAssembly object in one invocation. The [pilot](../bench/alpha6/pilot.py) checked two queries after each of 1,000 updates on both targets against a Python oracle, seed 631. All matched. Including newlines, o200k_base / cl100k_base counts were 322/318 for the guide (previously 322/320), 13/13 for `store.ra`, 17/18 for `schedule.ra` and 56/57 for the answer. This single trial measures neither total task cost nor transfer.

### Public checks

The [public probe](../bench/alpha6/public.json) measured JSON stderr for 500 unknown names, one long misplaced token and 500 wrong-arity calls. Sizes fell from 1,751,029 to 198 bytes, 100,143 to 161 and 1,102,645 to 656 respectively.

For `u64=x*x/1` on 16 MiB, elapsed time including process launch fell from 7.132 [5.917–8.120] to 4.084 [3.609–5.034] ms over 12 alternating pairs on logical CPU 6. The test suite overlapped this run. Every sum matched the independent calculation. The executable shrank from 16,296 to 4,888 bytes and exactly matched alpha 5's `u64=x*x` executable. This measures a redundant division in one stream.

All 120 baseline and 143 final candidate tests passed. Historical peer samples and output hashes verified. No new peer timings were collected.

## 2026-12-18 · ADR-0081 alpha 7 large literals, unsigned kernels and build controls

The [reproduction guide](../bench/alpha7/README.md) covers a busy Linux x86-64 host with a Ryzen 9 7940HS, Python 3.14, GCC 16 and Clang 22. Tables report median [min–max]. Each comparison used identical source across versions.

### Public probes

The [runner](../bench/alpha7/compare.py) alternated the order of each pair on logical CPU 10. [Samples](../bench/alpha7/public.json) include process startup and I/O.

| Probe | Pairs | Alpha 6 elapsed ms | Alpha 7 elapsed ms | Median reduction |
|---|---:|---:|---:|---:|
| Query with a 1 MiB string | 8 | 259.51 [212.90–442.88] | 119.49 [91.66–144.59] | 54.0% |
| High bit, `u64=(x&128)!=0` | 12 | 8.468 [7.758–10.757] | 5.281 [4.292–8.046] | 37.6% |
| Byte energy, `u64=x*x%65536` | 12 | 5.814 [5.386–6.125] | 3.493 [3.370–4.458] | 39.9% |

The query returned identical bytes. Median peak resident memory fell from 141,482 to 22,870 KiB. Each kernel processed 16 MiB of repeated byte values. All sums matched independent expectations. Both executables shrank from 16,296 to 4,888 bytes. They matched the alpha 6 binaries for `u64=x>127` and `u64=x*x` respectively. These improvements apply to equivalent expressions that previously missed the direct backend.

### Private Archipolia source snapshot

[Six pairs per command](../bench/alpha7/snapshot.txt) on logical CPUs 10 and 12 used 20 application units totaling 3,593,983 bytes. Query and emitted C outputs matched. The native object, assembly listing and wasm32 object also matched their alpha 6 hashes.

| Command | Alpha 6 elapsed ms | Alpha 7 elapsed ms | Median child CPU ms, 6 → 7 | Median peak RSS MiB, 6 → 7 |
|---|---:|---:|---:|---:|
| Camera context | 626.55 [519.6–750.7] | 252.20 [229.8–341.3] | 617.45 → 246.55 | 246.7 → 29.1 |
| Emit checked C | 901.50 [793.0–78,134.3] | 565.40 [494.1–614.7] | 825.60 → 514.30 | 247.3 → 61.6 |

All pairs favored alpha 7. The slowest alpha 6 C emission used only 743 ms of child CPU in 78.13 s elapsed. The table retains that outlier. The camera query used 59.7% less median elapsed time and returned the same amount of text.

### Archipolia 0.9.2 full builds

[Three rotating rounds](../bench/alpha7/build.txt) on logical CPUs 4 and 6 included generation, native and WebAssembly compilation, linking and packaging. Alpha 7 used a development snapshot. The driver launch column measures elapsed time from the start of the compiler step to the first GCC or Clang wrapper, after generation.

| Recipe | Elapsed s | Child CPU s | First driver launch ms |
|---|---:|---:|---:|
| Alpha 5 parallel processes | 8.78 [7.56–25.28] | 10.76 [10.70–11.78] | 194 [178–378] |
| Alpha 6 paired | 12.72 [10.95–22.17] | 13.11 [10.72–15.99] | 264 [246–293] |
| Alpha 7 paired | 14.04 [8.63–20.35] | 11.38 [10.76–16.03] | 155 [148–218] |

Alpha 7 reached the first driver sooner at the median but had the slowest median full build. The assembler step alone ranged from 0.04 to 16.88 seconds across nine runs. The parallel build regression remains unresolved. Repeat under controlled load on independent hardware before changing defaults.

Each build matched all six baseline artifact hashes. The game passed 111 scenarios. Native and WebAssembly agreed on 1,003,800 state values over 450,248 ticks and another 448 values in the reinitialization trace.

All 156 compiler tests passed. The historical peer verifier confirmed archived samples, filter token counts and hashes, array sources and unchanged output on its controls. This round collected no new peer timings, token counts or blind agent results.

## 2026-12-18 · ADR-0082 alpha 8 direct call order

### Blind author trials

The [experiment](../bench/alpha8/README.md) used 24 fresh sessions without project history. Each model, GPT-6.3 Astra (suffix 1) and GPT-6.2 Sol (suffix 2), attempted each task once per condition. Authors received the [brief](../bench/alpha8/brief.txt), one application guide and one task. The [harness](../bench/alpha8/verify.py) checked Linux and WebAssembly against independent Python expectations for 256 initial states. All 24 sessions eventually passed and 23 passed on the first draft.

The [recorded drafts](../bench/alpha8/trials.json) and [counts](../bench/alpha8/tokens.txt) use o200k_base / cl100k_base throughout. Final source counts the last passing answer. The measured packet adds guide, standard brief, task, every draft and every submission reply, including failures. It excludes environment setup, working directory instructions, agent tool wrappers and commands, reasoning and final feedback. These are partial counts. Actual billed usage was unavailable.

| Condition | First pass | Guide per session | Total final source | Total measured packets |
|---|---:|---:|---:|---:|
| A · Alpha 7, three tasks | 5/6 | 322 / 318 | 390 / 384 | 3,833 / 3,806 |
| E · Alpha 8, same three tasks | 6/6 | 317 / 316 | 324 / 320 | 3,582 / 3,576 |
| B · Explicit sequencing guide, two development tasks | 4/4 | 299 / 298 | 237 / 234 | 2,331 / 2,328 |
| C · Ordered call prototype, same two tasks | 4/4 | 300 / 299 | 202 / 202 | 2,300 / 2,300 |
| D · Revised compiler and comparison example, same two tasks | 4/4 | 313 / 312 | 198 / 198 | 2,348 / 2,348 |

Across the six matched A and E sessions, final source fell 16.9% / 16.7% and measured packets fell 6.5% / 6.0%. The median packet fell from 636 / 631 to 605 / 602. Five of the six baseline authors passed immediately. Astra's first vault draft redeclared a supplied function. Removing only that failed draft and diagnostic gives a baseline of 3,678 / 3,652 and reduces the estimated savings to 2.6% / 2.1%.

The [order](../bench/alpha8/order.txt) and [log](../bench/alpha8/log.txt) tasks informed revisions. In B versus C the ordered form reduced final source by 14.8% / 13.7%, but packet totals by only 1.3% / 1.2%. D's extra guidance cost more overall than C despite shorter answers. Authors asked about argument order, integer comparison results and cross-file visibility. The [vault](../bench/alpha8/vault.txt) task was held out from guide tuning. Its two matched packet totals fell from 1,404 / 1,393 to 1,210 / 1,204, including the sole repair. The compiler and guide changed together. A single run per model and task cannot establish a general first-pass benefit or isolate either change.

### Private Archipolia 0.9.2

All six reference artifact hashes changed. The new build passed 111 scenarios and the wheel check. Linux and WebAssembly agreed on 1,003,800 state values over 450,248 ticks and another 448 values in the reinitialization trace. The 16-frame vertex and uniform digest matched alpha 7 on both targets (`83071a8b41166fbe4f13bf53f7a8cff1074069c9a00d51285cd1eef02c76bea1`).

The [geometry timings](../bench/alpha8/geometry.txt) used logical CPU 10 on a busy Linux x86-64 Ryzen 9 7940HS host with GCC 16 and Clang 22. Ten pairs alternated which version ran first. Each process warmed up for ten steps per view, then timed 120 calls each to `step` and `frame` in each of four views. Sum the four elapsed intervals and divide by 480. Vertex counts matched per view. Median [min–max] milliseconds per step and geometry frame were 4.320 [3.365–4.926] for alpha 7 and 4.345 [3.374–4.841] for alpha 8. The candidate won six pairs but had a 0.6% higher median. The spread leaves the direction uncertain. This excludes GPU drawing and presentation.

All 159 compiler tests passed. The historical peer samples, filter token counts and hashes, array sources and unchanged control outputs verified. No fresh peer speed measurements were collected.

## 2026-12-18 · [ADR-0083](adr/0083-callback-order.md) alpha 9 callback order

### Blind author trials

Thirty fresh sessions paired GPT-6.3 Astra (1) and GPT-6.2 Sol (2) across conditions. A used alpha 8 (`b2bf1ee`). B used the candidate with the old guide, C and D used intermediate guides and E used the final guide. All attempted dispatch and switch. Radio entered at D. Only [ports](../bench/alpha9/ports.txt) was held out through final guide tuning.

[Counts](../bench/alpha9/tokens.txt) use o200k_base / cl100k_base. Each packet includes the guide, [brief](../bench/alpha9/brief.txt), task, all [drafts and replies](../bench/alpha9/trials.json). Setup, tool calls, reasoning and feedback are excluded. Billed usage was unavailable.

| Condition | First pass | Guide per session | Total final source | Total packets |
|---|---:|---:|---:|---:|
| A · Four tasks | 8/8 | 317 / 316 | 484 / 480 | 4,802 / 4,792 |
| B · Two tasks | 4/4 | 317 / 316 | 225 / 225 | 2,345 / 2,341 |
| C · Two tasks | 3/4 | 322 / 320 | 173 / 173 | 2,405 / 2,397 |
| D · Three tasks | 6/6 | 331 / 329 | 258 / 258 | 3,548 / 3,536 |
| E · Four tasks | 8/8 | 315 / 312 | 376 / 372 | 4,678 / 4,652 |

Across eight matched A and E sessions, source fell 22.3% / 22.5% and packets fell 2.6% / 2.9%, saving 8–20 / 10–23 tokens per session. Ports alone saved 39 / 45 packet tokens across two authors (3.1% / 3.6%). First-pass success was unchanged. One run per model and task limits generalization.

On dispatch and switch, B cost five more packet tokens than A under each tokenizer. Sol repaired missing parentheses around an `if` condition in C, the only retry. D added an example and both authors passed immediately, but the same two tasks still cost 12 / 8 more packet tokens than A. E changed both compiler and guide relative to A.

### Correctness and cost

[Replaying identical E source](../bench/alpha9/cross.txt) exposed the difference. Alpha 8 left callback order unspecified and missed 1,932 of 3,072 native rows against the [oracle](../bench/alpha9/verify.py). Alpha 9 missed none. Both passed every WebAssembly row. Using each condition's own compiler, [all 30 final answers](../bench/alpha9/replay.txt) passed at O1 and O3 on both targets. All eight A/E pairs produced identical default objects per target. [AArch64 under QEMU](../bench/alpha9/arm.txt) also passed all 16 A and E solutions with matching objects.

For [record arguments](../bench/alpha9/record.txt) of 8, 64, 512 and 4,096 bytes, compact calls and explicit temporaries produced identical x86-64 objects and GCC stack estimates at O1 and O3. Two 4,096-byte arguments still required an estimated 16,448 / 16,432 bytes of stack respectively.

Fresh [radio builds](../bench/alpha9/build.txt) emitted native and WebAssembly objects together on Linux x86-64, logical CPUs 4 and 6, GCC 16 and Clang 22. Eight pairs per model alternated order. Median [min–max] elapsed ms rose 3.6% from 204.38 [163.67–297.70] to 211.77 [157.03–303.97] despite E winning 10 of 16 pairs. Astra's median fell 12.3% and Sol's rose 4.5%. A [separate series](../bench/alpha9/concurrent.txt) overlapping game builds fell 6.8% from 277.82 [214.75–507.21] to 258.82 [218.56–379.17]. Repeat under controlled load. Object equality provides no runtime measurement.

### Regression controls

Historical Archipolia controls matched all alpha 8 artifact hashes, six for 0.9.2 and three for a newer snapshot. Native and WebAssembly agreed on state, reinitialization, HUD and 16 geometry frames for each. Version 0.9.2 passed 111 scenarios and the wheel check.

All 160 compiler tests, 24 alpha 8 author replays and 2,000 [alpha 6 pilot](../bench/alpha6/pilot.py) queries per target passed. Archived peer samples, token counts, hashes, array sources and control outputs verified. No new peer timings were collected.

## 2026-12-18 · [ADR-0084](adr/0084-byte-distance.md) alpha 10 native byte streams

### Blind author trials

GPT-6.3 Astra (1) and GPT-6.2 Sol (2) each attempted every assigned task once in fresh sessions. A used alpha 9 (`a864ec5`). B used the candidate with the same general guide. C used the candidate with only [STREAM](../skills/rillasm/STREAM.md). The A and B results on levels and mid informed that guide. Clip and power were held out until then.

[Counts](../bench/alpha10/tokens.txt) use o200k_base / cl100k_base. Each packet includes the guide, [brief](../bench/alpha10/brief.txt), task, [reconstructed standard shell commands](../bench/alpha10/count.cjs) containing every draft, and all submission replies. Final source is shown separately and counted once within commands. Setup, tool wrappers, reasoning and feedback are excluded. Billed usage was unavailable.

| Condition | First pass | Repairs | Guide per session | Total final source | Total packets |
|---|---:|---:|---:|---:|---:|
| A · Levels and mid | 4/4 | 0 | 103 / 102 | 69 / 69 | 1,121 / 1,117 |
| B · Levels and mid | 2/4 | 2 | 103 / 102 | 72 / 72 | 1,301 / 1,298 |
| C · Levels and mid | 4/4 | 0 | 59 / 58 | 52 / 52 | 928 / 924 |
| B · Clip and power | 2/4 | 3 | 103 / 102 | 40 / 40 | 1,336 / 1,332 |
| C · Clip and power | 4/4 | 0 | 59 / 58 | 42 / 42 | 918 / 914 |

All 20 sessions passed within three drafts. Sol made all five [repairs](../bench/alpha10/trials.json) in B, with three missing stream entries, one malformed declaration and one unsupported call. The same guide passed 4/4 in A, so the small sample leaves the failure rate uncertain. [Authors](../bench/alpha10/README.md) asked about stream entries and numeric predicates. Precedence and widening remained unclear to some after the revision.

Across eight matched sessions, the switch from B to C cut total packets from 2,637 / 2,630 to 1,846 / 1,838 tokens, down 30.0% / 30.1%. Counting only the successful submission and reply per session reduces the savings to 16.7% / 16.8%. Held-out packets fell 31.3% / 31.4% despite two extra source tokens. The trial supplied the correct guide. Loading both would erase the savings.

### Linux x86-64 correctness and performance

[Replay](../bench/alpha10/replay.txt) reproduced all 25 submission replies. Each final program passed the [oracle](../bench/alpha10/verify.py) at 17 lengths from 0 to 131,091 bytes. The candidate emitted identical SSE2 `psadbw` executables within each distance task across all six authors. The [domain check](../bench/alpha10/domain.py) passed all 65,536 byte and reference pairs at lengths 1–31 plus 4,096 unaligned buffers.

[Matched source measurements](../bench/alpha10/measurements.json) on logical CPU 10 of a Ryzen 9 7940HS with GCC 16.2.1 alternated order over eight build pairs and twelve process pairs per program. Each process read 16 MiB of repeated bytes 0–255. Times are median [min–max] elapsed ms including startup and I/O. CPU columns give median child user plus system ms.

| Sum | Build 9 | Build 10 | Build CPU 9 → 10 | Run 9 | Run 10 | Run CPU 9 → 10 |
|---|---:|---:|---:|---:|---:|---:|
| Distance from 37, masks | 105.29 [97.48–141.09] | 48.10 [40.97–64.78] | 103.25 → 47.04 | 17.02 [16.03–17.54] | 3.59 [3.43–4.50] | 16.53 → 3.34 |
| Ternary | 136.49 [114.47–166.72] | 45.88 [40.10–73.88] | 134.03 → 44.75 | 13.97 [12.36–15.25] | 5.03 [3.64–6.02] | 13.20 → 4.45 |
| Max minus min | 108.31 [103.17–113.79] | 41.52 [40.42–44.84] | 106.47 → 40.65 | 8.04 [7.42–9.19] | 3.61 [3.15–4.41] | 7.63 → 3.27 |
| High bit | 42.00 [39.43–43.97] | 44.15 [40.94–53.57] | 40.96 → 43.07 | 4.08 [3.59–4.65] | 4.05 [3.30–5.32] | 3.74 → 3.67 |
| Conditional square | 105.50 [102.41–120.82] | 105.88 [100.70–117.34] | 103.74 → 103.71 | 6.72 [6.25–7.70] | 6.72 [5.94–7.64] | 6.29 → 6.37 |

All three distance forms won every build and runtime pair and shrank from 16,296 bytes to the same 4,888-byte executable. The 2.23–4.74× runtime gains include switching from the C driver to the native driver. Both controls retained identical binaries across versions. Median builds rose 5.1% for high bit and 0.4% for conditional square.

In twelve alternating [kernel pairs](../bench/alpha10/kernel.c) the mask program lost ten one-byte pairs, rising from 1.45 [1.34–2.06] to 2.09 [1.97–2.32] ns per call (+44.1%). It won every pair at 15, 16, 17, 64 and 65,536 bytes, reaching 44.34× at 65,536. In [separate assembly trials](../bench/alpha10/short.json), specializing one byte saved 1.1% there but doubled median time at 65,536. A short scalar path also doubled it. Four-way unrolling saved 31.7% at 65,536 but cost 44.2% at 15.

For [held-out B and C answers](../bench/alpha10/guides.json), C won 12 of 24 build pairs and 21 of 40 runtime pairs on 4 MiB. Even Astra's identical clip binaries took 4.16 [2.70–5.51] versus 4.61 [4.05–5.43] ms. No consistent speed benefit follows from the guide.

All 162 tests passed. Archived peer samples, filter tokens and hashes, array sources and unchanged control outputs verified. No fresh peer timings were collected.

## 2026-12-18 · [ADR-0085](adr/0085-native-authoring.md) alpha 11 native authoring

### Guide trials

GPT-6.3 Astra (1) and GPT-6.2 Sol (2) each attempted every assigned task once in fresh sessions. The initial [four guides](../bench/alpha11/trials.json) used alpha 10 (`5b9c38d`). Product, energy and queue informed revisions. [Span](../bench/alpha11/span.txt) stayed unseen until D was frozen.

[Tokens](../bench/alpha11/tokens.txt) use o200k_base / cl100k_base. Packets include the guide, brief, task, [reconstructed commands](../bench/alpha11/count.cjs) containing submissions, and replies. Setup, tool wrappers, reasoning and feedback are excluded. Billed usage was unavailable.

| Guide | First pass | Guide per session | Total source | Total packets |
|---|---:|---:|---:|---:|
| A · Original application guide | 8/8 | 315 / 312 | 761 / 759 | 4,927 / 4,903 |
| B · Condensed | 8/8 | 185 / 184 | 757 / 755 | 3,883 / 3,875 |
| C · Promotion examples, excluding span | 6/6 | 214 / 213 | 540 / 538 | 3,078 / 3,072 |
| D · Tiny experimental guide | 8/8 | 144 / 144 | 719 / 717 | 3,517 / 3,517 |

Across eight matched sessions D saved 28.6% / 28.3% over A. The shorter guide accounted for 97% of both savings. On span the two authors used 173 source tokens in total under either guide and tokenizer. D omitted bitwise precedence and its example lacked an upper bound check.

All 30 answers passed the [native oracle](../bench/alpha11/verify.py) at O1 and O3. In six alternating [replays](../bench/alpha11/replay.txt) per answer, D won 26 of 48 matched O3 object builds and 18 of 48 [runtime](../bench/alpha11/native.c) comparisons against A. Product and span object hashes matched throughout. Sol's energy object grew from 2,040 to 2,056 bytes. The sample shows no consistent speed benefit from the guide.

### CLI latency

In [eight separate sessions](../bench/alpha11/query/trials.json), both versions supplied D and identical context for delta and rate. All passed first try and each answer produced identical objects across versions. [Packets including context](../bench/alpha11/query/tokens.txt) totaled 1,502 / 1,506 on alpha 10 and 1,503 / 1,507 on alpha 11. Authors did not have to discover the query.

Linux x86-64, Ryzen 9 7940HS logical CPU 10, GCC 16.2.1, Python 3.14.10. The [alpha 10 profile](../bench/alpha11/build.txt) of Astra's D energy answer found median translation of 0.31 ms over eight trials. Checking took 113.35 ms without local bytecode, 85.77 ms after `prepare` and 26.87 ms per check in prepared batches of eight.

The [CLI comparison](../bench/alpha11/query/timing.txt) used rate, ten alternating pairs per command and identical outputs. Times are median [min–max] elapsed ms per fresh process. Cold means no local compiler bytecode.

| Command | Alpha 10 cold | Alpha 11 cold | Alpha 10 prepared | Alpha 11 prepared |
|---|---:|---:|---:|---:|
| Context | 105.265 [73.592–121.141] | 68.276 [55.570–81.204] | 51.502 [32.685–64.050] | 30.760 [20.783–33.203] |
| Check | 94.842 [69.766–146.891] | 76.848 [60.872–83.225] | 48.496 [46.609–52.727] | 40.141 [39.164–42.809] |
| Object | 104.054 [101.134–110.848] | 97.911 [90.472–112.243] | 56.045 [54.027–59.034] | 56.233 [53.781–58.840] |

Alpha 11 won every context, JSON context, symbols, check and diagnostic pair. Prepared object time rose 0.3% despite winning six pairs. These small units leave full application builds unmeasured.

All 163 tests passed. Archived peer samples, filter tokens and hashes, array sources and unchanged control outputs verified. No fresh peer timings were collected.

### Reviewed native card and independent holdout

After D, review found that the example guarded only negative indices. [E](../skills/rillasm/NATIVE.md) checks both bounds, specifies comparison precedence and shows a private expression-bodied helper. Ten new E sessions and four additional A/D sessions bring the guide experiment to 44. The [flags task](../bench/alpha11/flags.txt) remained unseen until E was frozen. All passed first try. Both E authors guarded negative inputs for the mixed-sign test. Both requested more guidance on conversions.

| All five tasks × two authors | First pass | Guide tokens | Final source | Counted tokens |
|---|---:|---:|---:|---:|
| A | 10/10 | 315 / 312 | 867 / 867 | 6,077 / 6,051 |
| D | 10/10 | 144 / 144 | 835 / 833 | 4,335 / 4,337 |
| E | 10/10 | 158 / 158 | 802 / 800 | 4,442 / 4,444 |

E saved 26.9% / 26.6% of measured tokens against A. Selection costs were excluded. The [final replay](../bench/alpha11/final.txt) on alpha 11 found identical objects for six of ten A/E pairs. E won 25/60 builds and 31/60 native runs. Sol's queue median rose from 3.16 to 3.49 ms. No consistent runtime gain. The extra 107 o200k tokens across E compared to D buy the corrections above.

## 2026-12-18 · [ADR-0086](adr/0086-stable-core.md) alpha 11 and Rust

The [first run on CPU 6](../bench/rust-alpha11/first/results.md) showed large swings on arrays. The [repeat on CPU 10](../bench/rust-alpha11/results.md) used the same seeded input on the same Linux Ryzen 9 7940HS with rustc 1.100.1. To reproduce either run, copy its comparison directory outside the checkout before switching to `497145b9e3c083a0791bd9f7b6019eafa52d16f4`. Follow its reproduction commands from that revision’s root. Both reports include medians and median absolute deviations.

- **Streams.** On CPU 10, Rust took 3.37–4.55× as long to build the executables across six fresh builds per implementation. In 12 runs over 64 MiB + 37 bytes including launch and I/O, distance took 14.14 ± 0.90 ms in RillASM, 36.98 ± 2.12 ms with Rust iterators and 15.27 ± 0.79 ms with explicit Rust SSE2. Rust won ROT13 on CPU 10 and lost on CPU 6. All timed outputs matched Python.
- **Native functions.** RillASM took 1.40–1.87× as long to build the five objects individually, excluding the common link. Across 20 timed batches per task on CPU 10, energy and jumps together took 0.722 ± 0.006 ms versus Rust’s 1.880 ± 0.029 ms. Span lost at 1.682 ± 0.009 versus 1.030 ± 0.007 ms. Each language passed 137,540 reference checks per run and timed checksums agreed.
- **Arrays.** Rust had lower medians in all six baseline cells on CPU 10. AVX2 and Rust x86-64-v3 medians differed by under 4%. Target features differ and the 42 samples per cell came from six launches. Both passed the C harness.

The five native files used 384 / 383 source tokens in RillASM and 673 / 683 in Rust (o200k_base / cl100k_base). These compare guide E Astra drafts with purpose-written Rust. Total agent effort, whole applications and incremental builds remain unmeasured here.

## 2026-12-18 · [ADR-0086](adr/0086-stable-core.md) stable core

[Replay and raw data](../bench/stable/README.md) cover four new one-shot author sessions, two per task. The two aligned callback submissions produced identical 48-token source. Both failed under alpha 11 and passed under 2.0.0. Both 38-token library solutions passed on both versions. Per-author o200k totals including the task and guide were 525 and 227 respectively, excluding feedback and formatting. No retries or tool calls. The six alternating callback builds had medians of 114.02 and 114.00 ms. Incorrect baseline output precludes a speed comparison. Kernel objects matched across versions for each submission. The 2,256 versus 1,488 byte difference between authors merits investigation.

The 968-kernel operator matrix passed 993,168 calls and the typed matrix passed 8,736, including repeated calls across routes. Both held-out library implementations also passed the same C oracle with AArch64 GCC under QEMU. Replaying all 44 earlier native drafts at O1 and O3 passed. These checks cover one physical host. Scope, conditions and open research are explicit in the [2.x policy](STABILITY.md) and [roadmap](ROADMAP.md).

## 2026-12-20 · [ADR-0087](adr/0087-outreach.md) native authoring pilot

GPT-6.3 Astra and GPT-6.2 Sol each submitted one fresh `toll` draft per language without tools or repairs. All four passed 384 held-out C checks each, including input preservation. Independent [replay](../bench/author-cost/README.md) reproduced the object hashes and token counts and rejected both faulty controls (skipped equality and 32-bit square truncation).

Across both authors, RillASM 2.0.0 used 131 source tokens versus Rust 2021’s 217 on both encodings. Only RillASM received a guide. Counting each prompt and reply including feedback raised totals to 830 / 831 versus 597 / 598 (o200k_base / cl100k_base). Reasoning and billed usage were unavailable.

On Linux x86-64, Ryzen 9 7940HS logical CPU 10, each model had six alternating object build pairs excluding linking and twelve paired batches of 2,048 calls on 4,096 samples. Times are median ± MAD in ms. Rust built faster for both authors. Runtime results differed by author. One task leaves guide reuse and wider performance untested.

| Author | RillASM build | Rust build | RillASM batch | Rust batch |
|---|---:|---:|---:|---:|
| Astra | 56.61 ± 0.32 | 36.85 ± 0.16 | 3.62 ± 0.02 | 3.67 ± 0.02 |
| Sol | 59.50 ± 0.54 | 41.13 ± 0.17 | 4.51 ± 0.02 | 2.62 ± 0.02 |

## 2026-12-20 · [ADR-0088](adr/0088-release-gates.md) release gates and first 2.1 trial

The [roadmap](ROADMAP.md#release-gates-for-2124--2026-12-20) gates 2.1 on author effort and builds, 2.2 on reproduced correctness and diagnostic failures, 2.3 on native installation evidence and 2.4 on reuse and measured application performance. Preserve the Linux x86-64 [contract](STABILITY.md) throughout. The planned compiler migration will compare readable, idiomatic Rust stages against Python and independent oracles before any default changes. Rust in this trial is a peer implementation of the workload. All 169 tests passed with local cross tools enabled after nine skips in the initial run.

The [frozen plan](../bench/matched21/frozen/plan) compared the optional v2.0.0 guide, a [focused kernel card](../bench/matched21/frozen/short) explaining the automatic export prefix and optimized Rust 2021. Both RillASM groups used the unprepared compiler at `9c8048e`. Four positive stages passed and six faulty controls failed before recruitment. Twelve fresh GPT-6.3 Astra and GPT-6.2 Sol sessions covered two chains per group. One model wrote a widening bill and repaired two files. The other took over the threshold edit and then doubled a rebate with saturation. Each group tested both directions. All eight RillASM sessions and one of four Rust sessions requested the guide.

[Counts](../bench/matched21/costs.json) are o200k_base / cl100k_base. Visible totals include instructions, briefs, canonical commands, replies, failed work and feedback. Retrieval includes requests and responses for guides and source. Changed-file source is counted separately for comparison and already included in submissions. Reasoning, system context, wrappers, context replay, operator work and billed usage are outside the measurement.

| Assigned guide | First and final passes | Complete chains | Changed-file source | Retrieval | Visible total | Visible per correct stage |
|---|---:|---:|---:|---:|---:|---:|
| 2.0.0 | 6/8 | 1/2 | 274 / 270 | 719 / 714 | 2,314 / 2,301 | 385.7 / 383.5 |
| Focused | 8/8 | 2/2 | 264 / 262 | 566 / 556 | 2,152 / 2,136 | 269 / 267 |
| Rust | 8/8 | 2/2 | 1,147 / 1,154 | 1,030 / 1,038 | 3,460 / 3,475 | 432.5 / 434.4 |

All 24 first submissions compiled. No retries. [Session 4](../bench/matched21/4/log.json) used `rill_bill` in the source twice, so `nm` found `rill_rill_bill`. Both failures count. [Session 10](../bench/matched21/10/inherit.json) received the frozen reference and passed both edits. Manual signature review, export checks and the [C oracle](../bench/matched21/frozen/oracle.c) accepted the other 22 stages including these two. The oracle checks 15 lengths through 65,537 and seven thresholds, input preservation, output guards and audit. The broker’s cached file maps can contain later edits. [Replay](../bench/matched21/replay.py) reconstructs each draft from intact submission requests. A separate replay reproduced outcomes and both token counts.

Astra used 1,172 / 1,166 visible tokens for four original successes, 1,063 / 1,055 for four focused and 1,691 / 1,700 for four Rust. Sol spent 1,142 / 1,135 for two original successes, 1,089 / 1,081 for four focused and 1,769 / 1,775 for four Rust. Sessions spanned 9.15–14.64 seconds from the first request through the final compiler reply.

Rust cost less on first use at 336.5 / 336.5 per correct stage versus 343 / 340 focused and 756 / 752 original. The focused group spent more than the original on the handoff itself (663 / 660 versus 592 / 588 across two recipients) and less on the follow-up (369 / 364 versus 545 / 541). Retrieval timing varied. The focused card reduced total spend by 7.0% / 7.2% and cost per correct stage by 30.3% / 30.4% against the original. One repeated ABI mistake drives much of that difference. [Feedback](../bench/matched21/feedback.json) raised comparison masks, conditionals, saturation and the cost of resending whole files. Retire this brief. Keep the existing guide pending independent holdout evidence.

### Recipient builds and execution

[Raw samples and disassembly](../bench/matched21/native.json) cover one Linux x86-64 Ryzen 9 7940HS, logical CPU 10, Python 3.14.10, GCC 16.2.1 and rustc 1.100.1 (`-O`, panic abort, x86-64). The [driver](../bench/matched21/measure.py) ran one warmup, then six rounds rotating and reversing order. Values are median ± MAD in ms. Clean builds compile both stage 3 objects separately. Edits compare source bytes and rebuild only credits at stage 4, excluding linking. Every edited pair matched a full rebuild byte for byte. Batches time 1,024 bill and rebate pairs on 4,096 elements after checking correctness. All checksums agreed.

| Recipient | Clean | Edited | Batch | Final object bytes combined |
|---|---:|---:|---:|---:|
| 7 · Sol, original | 108.14 ± 4.25 | 57.05 ± 0.75 | 1.03 ± 0.01 | 3,368 |
| 8 · Astra, focused | 114.17 ± 2.74 | 59.38 ± 1.77 | 1.64 ± 0.13 | 3,384 |
| 9 · Sol, Rust | 81.83 ± 2.29 | 45.12 ± 0.39 | 1.61 ± 0.03 | 2,944 |
| 10 · Astra, original via reference | 107.31 ± 1.44 | 58.95 ± 1.51 | 1.44 ± 0.01 | 3,432 |
| 11 · Sol, focused | 112.96 ± 0.67 | 59.94 ± 2.98 | 1.52 ± 0.01 | 3,384 |
| 12 · Astra, Rust | 80.54 ± 1.05 | 44.51 ± 1.04 | 1.64 ± 0.08 | 2,944 |

Rust built faster and emitted smaller objects. Median child peak RSS across clean and edited builds was 160,634–161,528 KiB for Rust versus 45,036–45,944 KiB for RillASM. Unchanged checks took 53–68 µs by median for an external two-file comparison with fixed tools and flags, excluding build-system startup. Both focused batches trailed the original group. The two focused recipients produced identical objects, as did the Rust pair, so timing differences within each pair illustrate noise. Investigate mask versus conditional code and profile build stages before attributing these results to guidance or compiler design.

## 2026-12-20 · [ADR-0088](adr/0088-release-gates.md) signal holdout

Six fresh GPT-6.2 Sol and GPT-6.3 Astra sessions followed the [frozen plan](../bench/matched21/signal/plan) on the [reserved brief](../bench/matched21/frozen/holdout). Each wrote two exports in one file, summing squared distances above a threshold and flagging distances within it. The compiler, three guide options, host and accounting rules stayed the same as in the first trial. All four RillASM authors requested the guide. Neither Rust author did. The [C oracle](../bench/matched21/signal/oracle.c) checks 14 lengths through 65,537, nine thresholds, input preservation and output guards. The positive control passed. All five [mutants](../bench/matched21/signal/controls.c) failed as expected on threshold equality, narrow squaring, wrapped subtraction or an overrun.

All six compiled first try without retries. [Session 1](../bench/matched21/signal/1.json) repeated the earlier naming mistake, exporting `rill_rill_drift` and `rill_rill_flag`. Count its full cost and exclude it from performance comparisons. The other five passed signature, symbol and oracle checks. [Replay](../bench/matched21/signal/run.py) reproduced token counts, the failed exports, all valid object hashes, disassembly and checksum. Values below are o200k_base / cl100k_base. Visible cost includes source once through the submission.

| Guide | First and final passes | Source total | Guide request and reply total | Sol visible | Astra visible | Visible per correct answer |
|---|---:|---:|---:|---:|---:|---:|
| 2.0.0 | 1/2 | 136 / 135 | 224 / 222 | 491 / 488 | 468 / 466 | 959 / 954 |
| Focused | 2/2 | 134 / 130 | 150 / 146 | 441 / 436 | 439 / 434 | 440 / 435 |
| Rust | 2/2 | 449 / 447 | 0 / 0 | 526 / 525 | 507 / 506 | 516.5 / 515.5 |

The focused guide met the planned cost and correctness criteria on both projects. Here it saved 79 / 84 visible tokens across both authors (8.2% / 8.8%), including 74 / 76 from retrieval. One failed baseline answer accounts for most of the difference per success. Broker sessions took 5.97–12.53 seconds. [Feedback](../bench/matched21/signal/feedback.json) again raised comparison masks. Focused authors wanted examples of subtraction and widening. Retire this brief. Neither project tests discovery outside the supplied menu or transfer to stream programs.

[Native results](../bench/matched21/signal/results.json) show median ± MAD across six rotating, reverse-paired rounds after a warmup on logical CPU 10. Fresh object builds exclude linking. Each batch executes 1,024 drift and flag pairs over 4,096 elements.

| Session | Build ms | Batch ms | Peak child RSS KiB | Object bytes |
|---|---:|---:|---:|---:|
| 2 · Astra, focused | 53.872 ± 0.602 | 3.201 ± 0.005 | 45,580 ± 18 | 1,584 |
| 3 · Sol, Rust | 45.790 ± 3.624 | 1.781 ± 0.006 | 160,670 ± 78 | 2,184 |
| 4 · Astra, original | 52.831 ± 0.855 | 3.848 ± 0.012 | 45,324 ± 12 | 1,576 |
| 5 · Sol, focused | 54.538 ± 1.279 | 3.202 ± 0.013 | 45,590 ± 40 | 1,584 |
| 6 · Astra, Rust | 41.413 ± 0.651 | 1.787 ± 0.009 | 160,742 ± 48 | 2,184 |

Both focused authors submitted identical source. The Rust pair produced identical objects despite different source. Focused builds took longer and emitted eight extra bytes versus the single valid original. Focused batches ran faster here, reversing the earlier project’s ordering. Rust led all valid RillASM drafts in build and batch time at higher memory and object size. Only three distinct valid objects on one machine limit conclusions about generated code.

### Isolating the earlier billing slowdown

The [object swap](../bench/matched21/crossover.py) rebuilt the exact stage 4 objects from sessions 7 and 8, checked hashes and linked all four combinations. All passed the same oracle and checksum. [Sixteen rotating, reverse-paired samples](../bench/matched21/crossover.json) per combination after warmup on CPU 10 gave these batch times in ms (median ± MAD).

| Bill | Session 7 credits | Session 8 credits |
|---|---:|---:|
| 7 · comparison mask | 1.046 ± 0.009 | 0.992 ± 0.014 |
| 8 · conditional | 1.595 ± 0.011 | 1.541 ± 0.009 |

Changing only bill from 7 to 8 added 0.549 ms with either credits object. Changing only credits from 7 to 8 saved about 0.054 ms with either bill. A separate replay confirmed the ordering. Investigate these billing expressions before considering a compiler rewrite rule. The guide decision is limited to offering the tested [kernel card](../bench/matched21/frozen/short) unchanged as optional `skills/rillasm/ABI.md` for C exports. Keep the general guide in place.

## 2026-12-20 · [ADR-0089](adr/0089-build-profile.md) object build stages

The [driver](../bench/build21/run.py) exported v2.0.0 (`9c8048e`) twice on Linux x86-64, Ryzen 9 7940HS CPU 10, Python 3.14.10 and GCC 16.2.1. One export used the default launcher. The other ran `./rill prepare` once (57.42 ms, one observation, excluded below). Each [sample](../bench/build21/samples.json) rebuilt both stage 3 objects from matched recipients 7 or 8, then rebuilt only the preselected stage 4 credits file while retaining bill. The driver checked both object hashes and ran the C oracle after each stage. Stage 4 hashes also matched the original study.

Median ± MAD in ms over eight rotating, reverse-paired rounds after a warmup. Separate commands launch one process per object. Each batch launches a new process per stage, taking two requests for the clean build and one for the edit. Timings exclude writing source files, selecting changes, linking and verification. Clean means no prior output objects. Filesystem caches could remain warm.

| Recipient and compiler | Clean separate | Clean batch | Edit separate | Edit batch |
|---|---:|---:|---:|---:|
| 7 · default | 114.52 ± 8.45 | 87.23 ± 4.48 | 62.11 ± 4.00 | 61.41 ± 2.78 |
| 8 · default | 118.73 ± 10.26 | 85.43 ± 1.74 | 61.42 ± 4.63 | 64.70 ± 5.94 |
| 7 · prepared | 97.48 ± 0.75 | 84.15 ± 8.55 | 55.59 ± 4.20 | 55.44 ± 3.48 |
| 8 · prepared | 97.31 ± 3.18 | 84.72 ± 8.16 | 53.38 ± 2.14 | 55.44 ± 2.94 |

Batching reduced clean medians by 23.8–28.0% by default and 12.9–13.7% after preparation. It won 31 of 32 clean comparisons but only 7 of 32 single-file edits. Recipient 8’s median edit cost rose 5.3% by default and 3.9% prepared. No change detection or unchanged build was timed.

[Separate instrumented invocations](../bench/build21/trace.py) bypassed the shell launcher and timed one object each. Across the six recipient and file combinations per compiler, median frontend imports took 13.02–14.89 ms by default and 6.47–7.44 ms prepared. Across both configurations, importing subprocess took 3.78–5.00 ms, reading source 0.031–0.041 ms, parsing and checking 0.140–0.208 ms, C emission 0.018–0.032 ms and the GCC call 26.09–33.44 ms. Subtracting recorded stages from each traced elapsed time left 8.83–10.40 ms by median unclassified, including process overhead and instrumentation. These traces cannot isolate interpreter startup or predict a Rust frontend gain.

Next, test whether keeping one existing `batch` process across the full sequence saves time after charging launch, requests and replies. Verify outputs and failures before recommending reuse. This profile covers two versions of one small project on one host and leaves peak memory and runtime changes unmeasured.

### One process across the build sequence

The [sequence driver](../bench/build21/sequence.py) ran six object requests in five phases on the same host and pinned compiler without preparation. Build both files, recompile unchanged credits, edit credits, submit malformed credits and repair it. Each requested output was removed first. Padding and resetting the modification time kept size and timestamp fixed through the edits. All 320 successful requests across 64 measured sequences produced the expected objects. Both hashes and the C oracle passed after each successful phase. All 64 malformed requests failed without leaving a credits object. The live process returned a successful repair reply and still exited 1 at EOF because a prior job failed.

[Eight rotating, reverse-paired rounds](../bench/build21/sequence.json) after warmup, ms. Phase columns give medians. The last column gives the median ± MAD of per-round sums. Separate commands start a process per object. Restart starts a batch per phase. Live starts one batch during the clean phase and charges shutdown to repair. Times include request and response handling and exclude source writes, file removal, linking and verification between phases.

| Recipient and mode | Clean | Unchanged rebuild | Edit | Malformed | Repair | Sequence |
|---|---:|---:|---:|---:|---:|---:|
| 7 · separate | 110.44 | 57.03 | 59.52 | 22.22 | 59.61 | 309.66 ± 7.30 |
| 7 · restart | 89.13 | 62.15 | 60.31 | 24.10 | 61.46 | 296.12 ± 14.48 |
| 7 · live | 77.40 | 29.19 | 32.86 | 0.23 | 39.49 | 177.26 ± 1.94 |
| 8 · separate | 109.76 | 56.99 | 59.59 | 22.57 | 58.35 | 309.66 ± 4.92 |
| 8 · restart | 86.97 | 58.72 | 61.69 | 26.46 | 64.64 | 297.19 ± 6.51 |
| 8 · live | 79.22 | 29.18 | 31.89 | 0.22 | 36.22 | 178.67 ± 4.27 |
| 9 · rustc | 79.33 | 43.82 | 44.31 | 14.14 | 44.45 | 226.38 ± 5.11 |
| 12 · rustc | 78.53 | 43.18 | 44.28 | 14.25 | 44.60 | 225.59 ± 6.50 |

Keeping the batch open cut total medians 42.3–42.8% versus separate commands and 39.9–40.1% versus restarting per phase. Both comparisons held in every paired round. Subtracting the failed phase from each observed sequence still gave medians of 177.00–178.46 ms live versus 287.18–287.54 ms separate. The unchanged request really recompiled the file. The gain depends on sharing process state across requests, with no object cache or change detector.

Optimized rustc 1.100.1 used a fresh process per object and beat both nonpersistent RillASM modes on total time. The two Rust sources produced identical object pairs at each stage. Live RillASM had lower total medians against this peer setup. No persistent or incremental Rust peer, long-running service, memory growth or independent host was tested. The malformed cases exercise different language diagnostics. Measure adoption costs with fresh authors before changing guidance.

## 2026-12-20 · [ADR-0090](adr/0090-batch-client.md) Python callers for repeated builds

The [frozen trial](../bench/batch21/plan) compared Python calling the [standard CLI](../bench/batch21/standard) once per object with an [optional module](../bench/batch21/candidate) sharing one existing `./rill batch` process per context. Both used the same unprepared v2.0.0 compiler at `9c8048e`. Each task and interface had one fresh GPT-6.3 Astra and one GPT-6.2 Sol author. The first task requested a Boolean per job. The reserved task required diagnostic codes and preservation of earlier outputs. All eight first drafts passed. No tools or retries.

[Token counts](../bench/batch21/counts.json) are o200k_base / cl100k_base. Visible cost includes the supplied task, interface, instructions and complete reply with feedback. Source is a subtotal. Discovery, hidden reasoning, system messages, service overhead, operator time and billed usage were outside the measurement.

| Task and interface | Drafts | Source total | Visible total | Visible per correct answer |
|---|---|---:|---:|---:|
| Boolean · CLI | A, C | 132 / 130 | 540 / 534 | 270 / 267 |
| Boolean · module | B, D | 114 / 112 | 516 / 510 | 258 / 255 |
| Diagnostics · CLI | E, G | 276 / 275 | 707 / 706 | 353.5 / 353 |
| Diagnostics · module | F, H | 252 / 252 | 682 / 682 | 341 / 341 |

The module’s prompt cost three extra tokens on each encoding. Complete visible cost per correct answer fell by 12 / 12 tokens on the first task and 12.5 / 12 on the holdout. Both first-task module authors [asked](../bench/batch21/replies/) whether a rejection leaves the process usable. All four holdout authors staged outputs before replacing them and wanted clearer failure guarantees.

Independent replay reproduced counts, both passing [controls](../bench/batch21/controls.py) and eight expected failures for stale, aborting, misreporting and eager callers. Each draft passed the [oracle](../bench/batch21/oracle.py) on an empty iterator and seven sequential requests including repeated paths, spaces, fixed timestamps, invalid divisors or widths and recovery. The [C caller](../bench/batch21/caller.c) checked lengths 0–35. Earlier outputs survived the tested errors. Other failure modes remain unverified.

### Complete scripts and request intervals

[Raw samples](../bench/batch21/results.json) cover eight rotating, reverse-paired rounds after a warmup on Linux x86-64, Ryzen 9 7940HS CPU 10, Python 3.14.10 and GCC 16.2.1. Values are median ± MAD in ms. [Complete script time](../bench/batch21/replay.py) includes fresh Python startup, imports, process launch, source writes, object snapshots and shutdown. The [request intervals](../bench/batch21/timed.py) sum time while the iterator yields each job. They exclude caller setup and teardown, including opening and closing the shared context, and omit iterator file I/O. Only successful builds were timed.

| Draft and caller | Two clean requests | Three edit requests | Complete script |
|---|---:|---:|---:|
| A · Astra CLI | 111.63 ± 11.20 | 174.10 ± 4.06 | 308.37 ± 19.71 |
| D · Astra module | 71.64 ± 3.47 | 69.28 ± 3.87 | 172.99 ± 8.81 |
| C · Sol CLI | 105.85 ± 8.99 | 151.82 ± 5.83 | 273.45 ± 10.16 |
| B · Sol module | 71.36 ± 5.03 | 66.10 ± 2.65 | 164.70 ± 4.40 |
| G · Astra CLI | 109.18 ± 8.84 | 166.77 ± 5.13 | 300.42 ± 28.83 |
| F · Astra module | 70.96 ± 3.82 | 71.19 ± 4.17 | 187.72 ± 9.29 |
| E · Sol CLI | 106.83 ± 4.72 | 154.19 ± 6.13 | 290.92 ± 15.68 |
| H · Sol module | 70.84 ± 3.24 | 70.41 ± 4.52 | 179.90 ± 8.49 |

The module won 32/32 same-task, same-model script comparisons with 37.5–43.9% lower medians. Median child peak RSS ranged from 43,808 to 43,818 KiB for CLI scripts and 43,808 to 43,820 KiB for module scripts. `wait4` reports a peak. Combined process-tree memory was unmeasured. All 320 timed objects matched their respective CLI reference hashes (1,296–1,320 bytes). Replay confirmed all five outputs for every author against the C caller. Identical artifacts establish equivalent generated code here. Native runtime was not timed.

Both tasks met the planned gates for an optional Python client. The timing advantage includes process reuse. This trial leaves comparison with a handwritten persistent caller, discovery without a supplied interface, long-lived memory use and transfer to other hosts open. Retire both briefs.

**Production replays.** Independent review led to a [first correction](../bench/batch21/guarded.json) that prevents reuse after an interrupted exchange. The [final client](../rillbuild.py) also drains late replies during cleanup to avoid a broken pipe in the child. All five [client tests](../tests/test_batch_client.py) passed. Both replays used the same eight scripts and a copied, unprepared v2.0.0 launcher and compiler. In the [final replay](../bench/batch21/final.json), the recorded client SHA-256 matched the reviewed file (`05d08eaf446c…`). Complete script medians were 161.13–173.34 ms with the module versus 267.87–272.77 ms with separate calls, 36.0–40.9% lower across matched pairs with 32/32 wins. All five reference hashes matched across all three runs. Use the final replay for timing. The original symlink run had greater variation, and these runs cannot isolate the cost of the corrections.

## 2026-12-20 · Installation preparation for 2.3 · #51

The [archive replay and platform matrix](../bench/install23/README.md) cover one native Linux x86-64 host, GerbOS (Arch Linux, kernel 7.3.8-arch1-1) on a Ryzen 9 7940HS with GNU tar 1.35, Python 3.14.10, GCC 16.2.1, binutils 2.47 and glibc 2.44. The [first run](../bench/install23/first.log) used a fresh v2.1.0 archive (`24f30e3`). Three further pairs used [the tag](../bench/install23/baseline.log) directly and [a relocated install](../bench/install23/installed.log) after removing its extracted source. Staged tree `18676f2f9dda54ab4e06b4a614f22d9b6a3351df` adds the installer, replay, C caller, first log and tests to `8c88eaf`. Both versions report 2.1.0.

Times are wall ms per process. Repeat columns give minimum–maximum under concurrent test suite load. These samples establish reproducibility on this host and cannot isolate performance changes.

| Step | First run | Tag × 3 | Installer tree × 3 |
|---|---:|---:|---:|
| Extract archive | 13.485 | 13.139–17.781 | 10.757–14.696 |
| Install copy | — | — | 164.888–221.679 |
| Check | 50.268 | 36.902–51.370 | 38.045–44.320 |
| Build executable | 81.154 | 54.428–74.317 | 54.552–59.912 |
| Run counter | 1.945 | 1.141–1.666 | 0.455–2.363 |
| Emit header | 39.082 | 39.330–52.738 | 36.136–43.363 |
| Emit object | 66.812 | 40.034–53.573 | 55.884–57.290 |
| Compile and link C caller | 63.641 | 50.836–61.463 | 47.022–56.315 |
| Run caller | 2.367 | 0.961–2.625 | 0.906–1.579 |

All seven native runs printed `2` and passed the [C oracle](../bench/install23/caller.c) at zero, lengths 1–33 and 65,535–65,537. Hiding GCC consistently produced exit 1 and `E_TOOLCHAIN` with no object. All three installed copies also cross-built both programs with AArch64 GCC 16.2.0 and passed under QEMU 11.1.4. Native ARM64, Windows and macOS remain untested. The [2.x guarantee](STABILITY.md) stays limited to Linux x86-64. This parallel preparation leaves 2.2 pending and the release order unchanged.

**After review.** The [additional pair](../bench/install23/review.log) checks the generated declaration directly with C11 _Generic. Both the tag and relocated package passed again on Linux x86-64. The installed copy also passed the AArch64 cross-build and both emulated runs. The earlier intervals above exclude this pair. The new negative control removes the prototype from the test header and confirms the caller fails to compile. See [ADR-0092](adr/0092-installation.md) for the suite rerun.

## 2026-12-20 · Optional Rust byte review · [ADR-0093](adr/0093-byte-review.md)

On Linux x86-64 with Python 3.14.10 and rustc 1.100.1, all 181 suite tests and seven [standalone tests](../bench/byte-review/test.py) passed. The parser checkout (`8c93af9`) had no compiler changes from the separate native reference (`v2.1.0`, `24f30e3`). To replay, point `RILL_REFERENCE` at that tag’s checkout.

```sh
python3 -B -m unittest discover -s tests -v
RILL_REFERENCE=/path/to/v2.1.0 python3 -B bench/byte-review/test.py -v
```

Across all 256 byte inputs, the evaluator matched independent oracles for 144 generated expressions and four demos. Native objects also matched the four demo oracles. Both Chromium reports passed input and typed view checks. Runtime, token cost and human review benefits remain unmeasured.

## 2026-12-20 · Visual byte review · [ADR-0094](adr/0094-visual-review.md)

On Linux x86-64, the review changes based on `8c828bd` passed all 181 suite tests and seven [standalone tests](../bench/byte-review/test.py) with `v2.1.0` as the native reference. All seven [browser runs](../bench/byte-review/browser_test.py) passed in Chromium 159.0.8154.58. At both 375 px and 1280 px, the [checks](../bench/byte-review/browser_test.js) verified the ROT13 result and selected path for all 256 input bytes. Performance, token cost and human review benefits remain unmeasured.

## 2026-12-20 · Six opt-in review tools · [ADR-0095](adr/0095-review-tools.md)

The [six experiments](../bench/app-review/PLAN.md) extend `ae9010c`. On Linux x86-64, all 181 suite tests, nine standalone byte tests with `v2.1.0` as the native reference and five application tests passed. Eight byte and one application browser runs passed. The application index covered 272 names. Normal and debug builds had identical machine code in `.text`, with 27,531 of 27,694 instruction rows attributed to `.ra` lines.

The [separate array kernels](../bench/app-review/rules.c) ran on a Ryzen 9 7940HS. At 262,144 elements, median ns per element (minimum–maximum) across nine samples of 16 calls each were `fare` 0.2608 (0.1929–0.2885), `mend` 0.2957 (0.2356–0.3635) and `strike` 0.6335 (0.4377–0.9504). The [raw samples](../bench/app-review/trial.json) also cover 31 and 4,096 elements.

One additional browser run verified scoring in the offline reader exercise using synthetic answers. Ten browser runs passed in total. No human participants were tested. These numbers establish neither faster gameplay nor a comprehension benefit.

## 2026-12-20 · First-time game designer simulation · [ADR-0096](adr/0096-roleplay.md)

Using only selected explorer screenshots, one fresh AI reviewer playing a first-time game designer correctly predicted 12 hull remaining from 18 hull, 14 power and 8 guard. The reviewer flagged confusion between combat’s `strike`, its helper `one_strike` and the array benchmark `rill_strike`, and withheld a performance verdict pending frame profiling. All 181 suite tests and seven [application tests](../bench/app-review/test.py) passed on changes based on `2d882d9`, including the compiled `one_strike` example. The simulation provides no human data or evidence of a speedup.

## 2026-12-21 · First interface repair trial · [ADR-0097](adr/0097-interface-repair.md)

In the [frozen trial](../bench/width22/plan.md), four fresh agents used v2.1.0 (`24f30e3`) and four saw the expected declaration prefix in `E_ABI`. After a forced failure, [all eight](../bench/width22/events.json) fixed the interface on their first submission. Separate `sig` requests fell from 4/4 to 0/4. [Visible recovery tokens](../bench/width22/costs.json) per agent fell from 330 to 318 for widening and 341 to 330 for the map holdout (o200k_base), or 327 to 315 and 339 to 328 (cl100k_base). Submitted lines stayed at 13 and 17 tokens. Including [feedback](../bench/width22/feedback.json), four-session totals fell from 1,579 to 1,537 and 1,566 to 1,526 respectively. These two repairs exclude hidden reasoning and transport costs and cannot establish how often errors occur.

All 187 suite tests passed. The [Linux x86-64 replay](../bench/width22/native.json) produced identical headers, C and objects per task. The C oracle passed at both `-O0` and `-O3` and rejected both incorrect variants. Across ten samples per arm, median object build time was 76.82 ms (72.73–89.28) versus 77.44 ms (71.92–93.80). With 1 MiB of padding on the reference, the first candidate **slowed failing checks by 23.3%**, from 36.14 ms (34.81–46.82) to 44.55 ms (42.98–49.83). Program runtime was unmeasured. Evaluate the follow-up optimization separately.

## 2026-12-21 · Optimized signature extraction and repeat trial · [ADR-0097](adr/0097-interface-repair.md)

The [optimized replay](../bench/width22/optimized.json) reproduced all eight original sessions on Linux x86-64. The table compares v2.1.0 (`24f30e3`) with the combined diagnostic and line splitting change. Each cell gives median wall ms per command (minimum–maximum) across ten samples. The padded failure took 9.3% less time in this pairing. Ordinary failures took 1.2% longer and padded successes took 3.3% longer.

| Command | v2.1.0 | Optimized |
|---|---:|---:|
| Failing check | 40.27 (33.49–54.30) | 40.75 (36.04–54.83) |
| `sig` | 36.80 (29.66–87.54) | 35.51 (29.34–53.41) |
| Passing check | 40.64 (32.72–56.80) | 39.42 (33.57–63.62) |
| Object build | 109.28 (92.79–129.86) | 108.06 (86.13–126.07) |
| Padded failing check | 48.32 (39.81–73.68) | 43.82 (38.73–53.48) |
| Padded passing check | 37.62 (34.59–42.95) | 38.87 (34.59–47.48) |

In the [new subtotal trial](../bench/width22/confirm/plan.md), [four fresh agents](../bench/width22/confirm/events.json) restored the widening scalar reduction on their first submission. Both baseline agents requested `sig`. Neither candidate agent did. [Visible recovery tokens](../bench/width22/confirm/costs.json) per agent fell from 325 to 315 (o200k_base) and 323 to 313 (cl100k_base). Each submitted line cost 15 tokens. Including feedback, two-session totals fell from 755 to 739 and 750 to 733 respectively.

[Signature extraction alone](../bench/width22/confirm/result.json) used the same parsed reference with mixed line endings and 1 MiB of padding. After one warmup, 20 samples per version in alternating order gave medians of 5.19 ms (4.53–6.49) and 0.81 ms (0.54–1.51). All three repairs produced identical headers, C and objects across versions and passed the independent C oracles. All 188 suite tests passed in 45.347 s. Program runtime was unmeasured.
