# RillASM 2.0 evidence ledger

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
