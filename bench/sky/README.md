# Skylark frame-time regression

Use Linux x86-64, Python 3.10+, GCC, GNU binutils, SDL3 development libraries with pkg-config, Node with js-tiktoken 1.0.21, the [ARM cross tools](../../docs/PLATFORMS.md) and Git history including 643bb2f. Start at the repository root. Run timing separately on an idle host. Supply an available CPU to taskset.

```sh
python3 -B bench/sky/sample.py
python3 -B bench/sky/check.py
python3 -B bench/sky/tokens.py
python3 -B bench/sky/run.py --initial
python3 -B bench/sky/run.py
taskset -c 2 python3 -B bench/sky/run.py
python3 -B tools/check_evidence.py
```

[Profile](profile.json) samples the [previous source](baseline.rill) with a 1 ms CPU timer and debug line information over 24 runs. A stack lists the innermost function first, followed by any compiler-inlined callers. Out-of-line calls can hide outer frames. Unsymbolized addresses remain in the denominator. Profile and timing executables are built separately.

[Verification](check.json) combines three complementary checks.

* Compare all 256 glyph calls, 1,023 hill renders and 1,023 scene calls against the previous functions through their C ABI. Include disjoint, shifted, overlapping, identical and unaligned buffers. Compare all bytes including sentinels. Both source versions use the current lowering for this check.
* [The terrain oracle](hills.py) paints from far to near over random backgrounds, independent of the visible-span algorithm. Times include signed division boundaries and t=151864. At column zero the front layer can reach row 252 exactly. The renderer must still paint the visible layers behind it.
* [Scripted gameplay](states.py) feeds key masks into the existing update loop and substitutes stdin, stdout and fixed clocks for SDL calls in a temporary copy. Check seven state values per frame against a Python model for all four modes. Compare the entire frame stream to a digest independently captured from the previous source. The sensor input and presentation path is simulated. The standard SDL dummy test exercises the unmodified executable separately. Emulated ARM covers the headless substitution only.

The gameplay domain starts at t=−120. Ridge terms contribute at most 48, 15, 5 and 2 rows, totaling 70. This bounds the far layer at 202 and the near layer at 252. The near layer paints through the bottom of the frame. Every row starting at 202 has a visible terrain color because the far layer is at or above that row. This permits copying only the first 202 background rows after validating the full buffers. Prepaint the last 18 rows once. Each intermediate column stores the topmost visible position so far. The seven 5-bit glyph rows are packed into 35 bits and expanded on return to preserve the original glyph ABI.

[The measurements](timing.json) and [second run](repeat.json) use a clean 643bb2f checkout for the original compiler, an otherwise updated loop version with row fills expanded, and the [shipped source](../../apps/skylark.rill). The [initial run](inline.json) used [a different lowering](inline.h) for the same six-argument form. Compare alternatives within the same session. Each variant has one warm-up, seven uncached builds, and 15 shuffled 1,200-frame runs. For each run retain mean, median and nearest-rank p95 and p99. Report the median of each statistic across runs. Startup includes process launch, rendering one frame, writing 518,400 bytes through a pipe and exit. Whole-process bench times include the 1,200 timing lines. Separate peak RSS measurements use three launches. Every variant must pass SDL dummy mode and the original 360-frame replay. Frame timings exclude SDL presentation, physical input and display latency.

[Token counts](tokens.json) include complete source. Compare assembly for each stage across authored, compact, shortened ASCII and shortened Han variants. The decimal-only control rewrites the original hexadecimal integers and checks both target assemblies against the original. The two targets run on the same x86-64 host. These are source counts, with no inference about total agent cost.

The separate benchmark raster check replaces the timing print with a framebuffer write and compares the SHA-256 digest and length for all 1,200 frames. The original, updated loop control and shipped variant use the current compiler for this instrumented run. This check is outside the timing measurements.
