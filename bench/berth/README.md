# The Last Berth · native game arithmetic

The [game source](../../demos/berth/tides.rk) uses 42 o200k_base and 41 cl100k_base tokens including final newlines. The [trace](../../demos/berth/trace.json) records 88 calls that compute three route times and 206 calls that resolve both ships' damage. The native measurement replays the two sets separately, keeping their recorded arguments and order within each set. It excludes the game's state machine, WebAssembly, rendering and input. A few nanoseconds per native call do not establish perceptibly faster play.

## Changes

- For unsigned lanes, `power>guard?power-guard:0` equals `power-min(power,guard)`. A single packed unsigned minimum and subtraction avoid repeating loads and materializing a comparison mask. Reversed conditions and equality boundaries work when the nonzero branch subtracts in the matching direction.
- A numerical `x!=0` equals `min(x,1)`. Comparisons used as selection masks still require all bits set on true lanes.
- For direct AVX2 maps rooted at the recognized saturating subtraction or a binary arithmetic/bitwise/extrema operation with a numerical nonzero test as an immediate operand, handle two or three elements with a two-lane load and optional single-lane load. The unsigned check `count-2 <= 1` limits this to the two measured lengths. Other counts keep the regular loop and bounded scalar tail. No game names enter the compiler.

## Recorded results

[Raw samples](result.json) from a Ryzen 9 7940HS, Linux x86-64 CPU 6, GCC 16.2.1, CPython 3.14.10. Median ± median absolute deviation across six link-order medians, in ns per complete native kernel call. All arms use default AVX2 unrolling with the same direct-only command. Alpha is [863b330](https://github.com/micksoudant/rillasm/commit/863b330d346f355ec26bf73790126e4b23b0fdcc). The arithmetic arm adds only the two rewrites. The final arm also adds short-map handling. The checkout assembly must match the final arm using just the revised [AVX2 emitter](../../compiler/avx.py) over alpha.

| Kernel and inputs | Alpha | Arithmetic only | Final | Final faster than alpha |
|---|---:|---:|---:|---:|
| Sail, trace | 2.803 ± 0.245 | 3.001 ± 0.026 | 1.830 ± 0.178 | 6/6 |
| Damage, trace | 2.114 ± 0.140 | 2.476 ± 0.121 | 1.729 ± 0.022 | 6/6 |
| Sail, 4 elements | 1.965 ± 0.010 | 1.373 ± 0.040 | 2.203 ± 0.017 | 0/6 |
| Damage, 4 elements | 1.881 ± 0.343 | 2.391 ± 0.109 | 2.170 ± 0.165 | 2/6 |
| Sail, 257 elements | 9.593 ± 0.089 | 8.243 ± 0.083 | 8.210 ± 0.038 | 6/6 |
| Damage, 257 elements | 15.814 ± 0.088 | 8.081 ± 0.051 | 8.379 ± 0.221 | 6/6 |

For the captured lengths the final arm ran 1.53× and 1.22× as fast as alpha respectively. Rewrites alone lost on the replay despite smaller machine code. Layout, input length and the caller matter. Four-element sailing regressed consistently. At 65,536 elements both changes in median were small relative to spread. Function body bytes from GNU nm went from 354 to 371 for sailing and 381 to 311 for damage. Total body bytes fell from 735 to 682. Nine fresh assembly emissions after warmup took 31.51 ± 0.53 ms on alpha, 31.74 ± 1.17 ms for the rewrites and 32.63 ± 1.63 ms for the final arm. There was no measured build win in this isolated experiment.

## Verification and method

[The runner](measure.py) checks every trace record against independent Python arithmetic. It links all six permutations of the three variants to the [same C caller](caller.c). Each order warms once and rotates the variants over 12 timed batches. The trace batches include the caller loop and indirect calls and check all recorded outputs after each batch. The nine control lengths use synthetic inputs with a checked sentinel. Samples in different orders share the same machine and compiled code. Compare all sizes before changing defaults again.

[Native tests](../../tests/test_game_codegen.py) guard input and output buffers against overruns and check unroll factors 1, 2, 4 and 8 across counts 0–257. They include wraparound, unsigned extremes, reversed conditions, unchanged mask semantics and close nonmatching expressions. The tests execute 91,848 calls including related map and reduction controls.

Use the measured checkout on Linux x86-64 with AVX2, Git history, Python, GNU binutils, GCC, tar and Node with js-tiktoken 1.0.21 available. Choose an available core in place of 6. The verifier checks source and assembly hashes, sizes, token counts, trace values and timing statistics. Retiming prints new JSON to stdout.

```sh
python3 -B -m unittest discover -s tests -p test_game_codegen.py -v
python3 -B bench/berth/verify.py
taskset -c 6 python3 -B bench/berth/measure.py
```

## Linking an application

[Object measurements](objects.json) on the same host, pinned to CPU 6 with [objects.py](objects.py). Each arm ran a warmup and 12 rotating trials on a warm filesystem. Native AVX2 build medians ± MAD were 39.54 ± 2.91 ms using the earlier `asm` and GNU as commands and 48.50 ± 2.49 ms for the new single `obj` command, including output staging. The objects occupied 1,632 and 1,560 bytes. A single `wasm` invocation with Clang 22.1.8 took 130.24 ± 8.17 ms and produced a 509-byte standalone module. The old command line, compiler and output policy all changed between native arms. This is an integration convenience with a measured latency cost on this run. An exploratory direct spawn path also trailed its control, so it was discarded.

Each native object was linked to the C host and the trace checked. Node verified all calls against the standalone Wasm output. Only object or module creation is timed. Run `taskset -c 6 python3 -B bench/berth/objects.py` with Clang, wasm-ld and Node alongside the native toolchain. The [headless prototype](../../demos/berth/README.md) is retained for comparison with independent applications.
