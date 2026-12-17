# Compiler startup and build staging

Run `taskset -c 10 python3 -B bench/startup2/measure.py` on Linux x86-64 with Git history through `8b00b07`, GNU assembler and linker, tar and executable temporary storage. Select an available core. [Raw samples](result.json) include source hashes, executable hashes and tool versions.

Wall time in ms, median ± median absolute deviation across 15 shuffled rounds after one warm-up. Each measurement starts a fresh process with a warm filesystem on a Ryzen 9 7940HS, Linux CPU 10, Python 3.14.10 and GNU ld 2.47. Batch times include the entire batch.

| Operation | Baseline | Staging | + Launcher | + Prepare | Checkout | Checkout prepared |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Check ROT13 | 23.03 ± 1.01 | 22.65 ± 0.36 | 23.03 ± 0.51 | 17.12 ± 0.87 | 22.74 ± 0.54 | 17.22 ± 0.62 |
| Check 32 kernels | 26.12 ± 1.75 | 25.04 ± 1.31 | 26.57 ± 1.69 | 19.30 ± 0.88 | 25.27 ± 1.19 | 20.04 ± 1.39 |
| Build ROT13 | 40.08 ± 0.99 | 33.51 ± 1.04 | 33.94 ± 1.06 | 26.50 ± 0.44 | 32.69 ± 0.67 | 27.07 ± 0.83 |
| Build 8 XOR filters | 79.11 ± 2.22 | 65.28 ± 2.24 | 66.54 ± 4.72 | 58.91 ± 2.69 | 66.51 ± 1.66 | 61.03 ± 2.41 |
| Compile and run ROT13 | 37.59 ± 1.15 | 35.99 ± 1.20 | 35.56 ± 0.99 | 31.25 ± 1.25 | 37.16 ± 2.24 | 29.48 ± 0.93 |

The first four columns isolate changes on `8b00b07`. Staging replaces only `executable()`. It avoids eager pathlib and tempfile imports for builds, links in a private directory beside the destination, then atomically replaces the requested output. The launcher imports the compiler entry point in isolated mode. The fourth column adds checked Python bytecode. The last two columns capture a concurrent development snapshot including other changes, with and without preparation. For attribution use the first four columns.

Every build starts with the output absent. All nine executables matched their baseline SHA-256 across all rounds and passed an independent Python oracle over 257 repetitions of every byte value. Validation and output removal are outside build timings. Compile and run includes compilation, linking, execution and I/O. This experiment measures compiler latency. There is no evidence here of a speedup in the executable itself.

## Tradeoffs

- With the new launcher alone on top of staging, the check batch median rose by 1.53 ms relative to staging and 0.45 ms relative to baseline. Those differences are small compared with the spread. Unprepared checks show no clear improvement.
- In a trusted writable checkout `./rill prepare` builds checked-hash bytecode in `compiler/__pycache__`. Nine empty-cache trials took 47.77 ± 0.33 ms for the isolated version (80,693 bytes) and 50.61 ± 2.14 ms for the checkout (89,141 bytes). Using the isolated medians, preparation pays off after about seven ROT13 builds or nine checks. Single launches can skip it. The launcher uses `-B` so normal commands never write caches. Edits invalidate prepared entries even at unchanged size and timestamp. Run preparation again to cache updated code. Python's ordinary timestamp-based caches from other tools still follow their own validation rules.
- Build staging avoids a persistent compiler, a background service and an output cache. Python startup, parsing and each invocation of the assembler and linker still cost time. Batching shares startup. These results apply to the measured host and workloads.

## Final checkout repeat

A [second measurement](repeat.json) used the same seed and protocol after all compiler changes, including bounded extrema and AVX2. All nine program hashes matched the first trial. Absolute times moved across runs. Compare columns within a run.

| Median ± MAD in ms | Baseline | Checkout | Checkout prepared |
|---|---:|---:|---:|
| Check ROT13 | 18.92 ± 0.16 | 19.36 ± 0.22 | 13.97 ± 0.25 |
| Check 32 kernels | 21.16 ± 0.18 | 22.01 ± 0.55 | 16.48 ± 0.18 |
| Build ROT13 | 35.43 ± 0.97 | 28.90 ± 0.82 | 23.22 ± 0.39 |
| Build 8 XOR filters | 63.13 ± 2.58 | 55.32 ± 1.69 | 47.91 ± 0.83 |
| Compile and run ROT13 | 34.61 ± 0.96 | 33.45 ± 0.71 | 27.31 ± 0.11 |

Preparation took 41.54 ± 0.39 ms and wrote 97,560 bytes. With these medians, eight separate builds amortize preparation compared with an unprepared checkout. Unprepared checks regressed slightly. There is no claim of faster checks without preparation. Use `python3 -B bench/startup2/verify.py` to check the statistics and final compiler hashes.
