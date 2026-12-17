# Separating startup, compiler work and executable speed

Compare the [first 2.0 compiler](https://github.com/micksoudant/rillasm/commit/a0cc8f6b201e63157d56f5b9a2c3ac3601490b81) with [90636b7](https://github.com/micksoudant/rillasm/commit/90636b73a8ed2bf5f3e918881f5e0f67a42d8535). [Full data and interpretation](../../docs/LEDGER.md#builds-and-byte-streams) · [Timings and compiler digests](result.json) · [Check timings](checks.json) · [Startup probe](startup.json).

## What reached 10×

| Median elapsed time | Old, separate | Revised, separate | Revised, batch |
|---|---:|---:|---:|
| 32 independent file checks with ABI replies | 704.08 ms | 721.68 ms | 24.63 ms |
| 16 distinct source edits built and linked | 1,443.66 ms | 626.17 ms | 96.73 ms |

Both batch measurements include the new process starting once. All edits recompile. No previously generated code is reused. Each of five shuffled rounds runs all three modes. Each single-command trial starts a fresh process. Warm file caches in all modes. The revised 32 individual checks were 2.5% slower in this sample. The 16-build batch saved 14.93× versus the original compiler and 6.47× versus separate revised builds. These are throughputs for a fixed set of jobs. A request that must finish before the next can be specified has different latency.

## Where the other targets stand

- **One build.** A tenfold improvement over the 90.66 ms ROT13 build would require 9.07 ms. The revised median is 38.22 ms. Across a separate 31 samples, just starting the current launcher to print its version took 23.26 ms, and checking the filter took 24.10 ms. Running an empty Python process with the same isolation flags took 7.66 ms. The measured startup alone exceeds the budget for this launcher. A different implementation could have a lower cost.
- **Full execution.** A tenfold improvement would require about 0.39 ms on the 8 MiB + 37 byte workload. The revised identity map took 2.00 ms with the same stream driver and regular-file I/O. ROT13 took 2.19 ms and posterization 2.04 ms. This control estimates the work shared with copying. It is not a physical limit. Separating I/O and timing in-memory pipelines would answer a different question.
- **File size.** Both demo executables shrank from 16,328 to 4,888 bytes. The new native path strips symbols and uses a static position-independent executable with a syscall driver. Library linkage differs. Compare on-disk files separately from memory consumption or instruction count.

The [build and execution driver](check.py) uses the same explicit source in each version. The 16 edits apply different XOR masks to the two outputs. Every build is exercised on all 256 byte values. Execution timing covers process startup and I/O using pre-opened files. Each output file is verified after timing against the expected bytes. Input seed 217. No fsync. [Checks](checks.py) verify the full expected response for each distinct kernel name and expression. For [startup](startup.py) the first round warms the file cache and is discarded, as in the paired trials.

## Replay

Run from the root with full Git history, tar, Linux x86-64, GNU as and ld, GCC, Python 3.10+ and an executable temporary directory. Replace CPU 6 with an available core if needed. Hardware, OS and compiler versions can affect every measurement.

```sh
taskset -c 6 python3 -B bench/speed/check.py
taskset -c 6 python3 -B bench/speed/checks.py
taskset -c 6 python3 -B bench/speed/startup.py
```
