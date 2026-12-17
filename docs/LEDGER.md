# RillASM 2.0 evidence ledger

## 2026-12-17 · 2.0.0-dev baseline

This ledger starts with the standalone .rk compiler. [Prototype measurements](https://github.com/micksoudant/rillasm/blob/262e0f9f96c831b763e1b1e88ea1d4e4d518809a/docs/LEDGER.md) belong to the earlier implementation. No performance or agent comparison carries forward.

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
