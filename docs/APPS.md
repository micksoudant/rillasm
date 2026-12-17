# Application results for RillASM 0.2

On Linux x86-64, a Ryzen 9 7940HS and GCC 16.2.1, the runtime-dispatched build was **1.93–3.86× faster than GNU coreutils 9.12 with file output** on the four tested Base64 workloads. The comparison includes process startup and I/O. It measures the complete command, including option parsing, validation and writing all output.

## Base64

Median elapsed milliseconds over nine interleaved runs. The speedup is GNU time divided by dispatch time.

| Task | Destination | GNU | Scalar | Dispatch | Speedup |
|---|---|---:|---:|---:|---:|
| Encode unwrapped | tmpfs file | 47.64 | 57.48 | 24.68 | 1.93× |
| Encode wrapped | tmpfs file | 61.97 | 59.36 | 27.01 | 2.29× |
| Decode unwrapped | tmpfs file | 89.11 | 64.87 | 23.06 | 3.86× |
| Decode wrapped | tmpfs file | 82.96 | 43.92 | 22.55 | 3.68× |
| Encode unwrapped | /dev/null | 31.83 | 41.24 | 8.73 | 3.64× |
| Encode wrapped | /dev/null | 44.22 | 44.23 | 9.86 | 4.49× |
| Decode unwrapped | /dev/null | 74.93 | 51.76 | 11.12 | 6.74× |
| Decode wrapped | /dev/null | 112.07 | 54.14 | 12.85 | 8.72× |

The scalar path lost to GNU on unwrapped encoding. The dispatched binary checks for AVX-512F, BW and VBMI. It handles groups of 48 input bytes or 64 output symbols using byte permutations, bit extraction and pairwise multiplication. It reuses overlapping groups on 76-column lines. The scalar path handles short or irregular data. The algorithm is [in RillASM](../apps/base64.rill). Its vector operations lower through GCC intrinsics. No system Base64 routine implements the demo.

The fixture was 32 MiB plus one pseudo-random byte, with Python-generated encoded inputs. Each executable wrote a regular file for hash comparison against Python before timing. Each combination had a warm-up. Logical CPU 2 was pinned, program order shuffled, and each destination measured separately. Output creation/truncation was outside the clock. Files used memory-backed /tmp without fsync. No physical-disk or network throughput is implied. Load and frequency varied between batches. Compare programs within a row. See [all timings and output hashes](../bench/apps.json).

### Limits of the optimization

[Buffer-size sweep](../bench/sweep.json) covers 12 configurations with GNU output verification. The default 58,368-byte chunk was within 0.5% of the best summed medians. Larger buffers and loop unrolling did not provide consistent benefits. The output path matters. For example, plain encoding rose from 8.73 ms with discarded output to 24.68 ms with a regular file. This is evidence for reducing copying and output overhead as the next experiment. It does not establish a theoretical lower bound. Memory mapping static inputs, other vector widths and parallel processing remain untested. Keep the stream-compatible path for pipes.

### Correctness

The [CLI checks](../tests/test_apps.py) cover short input, alignment, buffer boundaries, padding, custom wraps, clustered options, stdin, files and write errors. The [differential test](../bench/compat.py) matches GNU stdout and status in 2,360 decode cases. Both targets passed 48 additional ASan/UBSan round trips each. LeakSanitizer was disabled because it could not run under tracing here. Help, localization and diagnostic text differ. The compatibility sample cannot prove parity on all possible inputs.

## Skylark

The 480×270 renderer produced 1,200 timed frames with a **0.076 ms median**, **0.124 ms p95**, **0.207 ms p99** and **0.872 ms maximum**. The frame budget at 60 Hz is 16.67 ms. These timings exclude the physical display, input latency, frame pacing and presentation. The game loop targets 60 Hz. A headless SDL smoke test exercised 160 interactive frames. The 360-frame deterministic replay matched the original renderer byte-for-byte, as documented in [ADR-0006](adr/0006-skylark.md). The headless replay follows a scripted flight.

## Reproduce

From the repository root, with GNU coreutils 9.12, GCC, Python 3.10+ and SDL3 development files installed, run the following.

```sh
python3 -B -m unittest discover -s tests -v
python3 bench/compat.py --sanitize
python3 bench/apps.py > /tmp/rill-apps.json
python3 bench/sweep.py > /tmp/rill-sweep.json
./rill asm apps/base64.rill --target dispatch -o /tmp/rill64.s
```

## Source tokens

The [token experiment](../bench/app_tokens.cjs) uses js-tiktoken 1.0.21. It expands the two apps, compacts the expanded sources and checks all three assembly strings for exact equality. Baseline x86-64 was selected for Skylark and runtime dispatch for Base64. See [counts and assembly hashes](../bench/app_tokens.json).

| Program | Original | Explicit | Compact | Reduction from explicit |
|---|---:|---:|---:|---:|
| Base64 | 1,595 | 1,871 | 1,447 | 22.7% |
| Skylark | 3,897 | 4,563 | 3,477 | 23.8% |
| Combined, o200k_base | 5,492 | 6,434 | 4,924 | 23.5% |
| Combined, cl100k_base | 5,509 | 6,440 | 4,936 | 23.4% |

The compact output is 10.3% shorter than the two original files on o200k_base. The saving includes formatting, removing comments and syntax changes. Keep readable originals in version control. These counts exclude agent instructions, tool output and retries.
