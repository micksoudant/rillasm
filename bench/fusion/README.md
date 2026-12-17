# One pass over a byte array

[compose](fuse.py) substitutes the previous checked lane for each load in the next unary u8 map. The stages are total functions with no effects visible between them. The caller must need only the final output. Each operation still wraps to u8. Argument names can differ or overlap between stages. The first map supplies the parameter names. A temporary name of `main` selects the existing stream kernel emitter. The benchmark gives each assembly export a unique symbol before linking. The language and CLI are unchanged.

## Measurements

Linux x86-64, AMD Ryzen 9 7940HS, CPU 8, GCC 16.2.1. Each cell gives separate median time divided by fused median time on the same backend. Higher is better. Sizes in bytes.

| Stages | Backend | 7 | 32 | 257 | 4,096 | 65,536 | 16 MiB + 37 |
|---|---|---:|---:|---:|---:|---:|---:|
| Negative → posterize | SSE2 | 1.82 | 1.88 | 1.61 | 1.50 | 1.71 | 2.02 |
| Negative → posterize | GCC | 1.71 | 2.10 | 1.20 | 1.23 | 1.28 | 1.88 |
| Lowercase → mask digits | SSE2 | 1.28 | 1.27 | 1.14 | 1.19 | 1.20 | 1.74 |
| Lowercase → mask digits | GCC | 1.05 | 1.45 | 1.14 | 1.14 | 1.24 | 2.04 |
| ROT13 → lowercase | SSE2 | 1.16 | 1.35 | 1.12 | 1.09 | 1.09 | 1.43 |
| ROT13 → lowercase | GCC | 1.86 | 1.12 | **0.83** | **0.81** | **0.84** | 1.17 |
| Reverse bits in three steps | SSE2 | 1.36 | 1.30 | 1.13 | 1.08 | 1.10 | 2.16 |
| Reverse bits in three steps | GCC | 1.68 | 1.39 | 1.17 | 1.12 | 1.07 | 2.08 |

The GCC ROT13 pipeline at 4,096 bytes rose from 400.44 ± 11.37 to 494.73 ± 5.11 ns per call. The same stages with direct SSE2 went from 355.48 ± 2.79 to 324.78 ± 3.80 ns. At 16 MiB + 37 the largest ratio, SSE2 bit reversal, was 3.374 ± 0.339 versus 1.563 ± 0.150 ms. Values are median ± median absolute deviation. [Raw batches, medians, spread and digests](result.json) cover every cell. Some differences are small relative to spread. These exploratory cases include a second text pipeline added after a preliminary run of the other three.

## Replay

From the repository root with Python 3.10+, Linux x86-64, GCC and an executable temporary directory, select an available CPU.

```sh
taskset -c 8 python3 -B bench/fusion/measure.py
```

[The driver](measure.py) parses [six stages](cases.rk) and the existing [posterize](../../demos/posterize.rk) and [ROT13](../../demos/rot13.rk) demos. Independent tables use integer division, Python byte case conversion and translation, the ROT13 codec and string reversal of binary digits. The [caller](caller.c) repeats a permutation of all 256 bytes. Before timing each implementation it checks unaligned input and output, lengths 0–33, 255–272 and all measured sizes with output canaries. It also checks the final output after timing each size.

The two variants link into one process per pipeline and backend. Both use the same source and destination with preallocated disjoint scratch for the separate calls. The driver checks the direct SSE2 vector loop for one input load and one output store per 16 bytes. Thus two or three passes transfer 4 or 6 logical array bytes per input byte versus 2 when fused. Cache effects and physical traffic were unmeasured.

Warmup doubles a shared iteration count until both batches reach 2 ms or the count reaches 2²⁴. Twelve measured pairs alternate order. Timings include the caller loop and function calls. The separate wrapper calls each stage in order. Compilation, process startup, allocation and I/O are excluded. The large case passes the entire array to each stage. A tiled implementation may keep intermediates in cache. No comparison to tiling, stream execution or other machines was made.

## Limits

Checked maps must have exactly one input followed by one destination. Negative checks cover other signatures, empty chains, expanded expression depth above 256 and expanded trees above 4,096 nodes. The node cap is local to this experiment because repeated loads can multiply traversal cost. Direct SSE2 keeps constants live across iterations. A chain of 17 distinct XOR masks compiles stage by stage and exceeds its register budget when fused. The test requires that diagnostic. Before production use, retain a way to split or decline a fusion when emission fails or measured performance regresses.
