# Native output of the submitted kernels

An exploratory audit after the [blind pilots](../README.md). Each of the 59 submitted packets was decoded in its own notation. The audit restored the original function order to remove the task rotation. It kept the actual operations, operand order and signatures. The original packets, including their original-order hashes, remain in [A](../A.json) and [B](../B.json).

**All 59 matched the reference header for their wave. For identical trees, all three routes matched byte for byte within the route.** Five distinct sets of expression trees remained. The audit reran the independent native tests for each representative, including emulated AArch64. Unsubmitted slot 01 is absent here and counts as a failure in the pilot.

|Set|Packets|Difference from reference|Changed assembly|
|---|---:|---|---|
|A0|36|Reference|None|
|A1|5|In skew and charge, multiply by 3 on the right|Direct AVX2 only|
|B0|4|Reference|None|
|B1|13|In carry, add v and u in reverse order|Direct AVX2 only|
|B2|1|B1 plus multiplication by a predicate in skew|All three|

A1 had five postfix authors. The direct emitter used a separate `vmovdqu` before `vpmulld` instead of folding a memory operand into the multiplication. Its skew median was 4.11% and 4.05% slower than A0 in the two runs. B1 changed which carry input loads first. B2 was postfix slot 56. The direct loop used a 0/1 mask and a second multiply in place of `vpblendvb`. **B2 skew was 8.55% and 8.41% slower than B1**, holding carry fixed, or 6.47% and 9.28% slower than B0. The whole B2 batch lost 0.79% and 2.27% versus B1. GCC baseline skew lost 1.14% and 0.45%. These are differences between correct implementations. They do not establish that postfix causes a slowdown. Test operand canonicalization and predicate lowering independently before relying on an agent to choose the fastest form.

## Measurements

An initial audit accidentally emptied the sample arrays when resetting between series. We discarded those timings and reran both series with copied arrays. All archived medians and deviations were recomputed from the retained samples.

AMD Ryzen 9 7940HS, Linux x86-64, CPU 6, Python 3.14.10, GCC 16.2.1, release compiler settings and direct unroll 4. Two shuffled series, 11 samples each. Cells show median ± median absolute deviation for the first / second series. Timed each distinct assembly once per round, so A1 shares A0 baseline and B1 shares B0 baseline. Raw values, checksums, linked byte sizes, slot groups and digests are in [result.json](result.json).

|Set and route|Build ms|Batch ns per lane per kernel|Skew ns per lane|
|---|---:|---:|---:|
|A0-x86|52.4802 ± 1.4273 / 51.8785 ± 1.2605|0.1361 ± 0.0033 / 0.1327 ± 0.0034|0.0782 ± 0.0009 / 0.0790 ± 0.0015|
|A0-direct|1.3851 ± 0.1311 / 1.2055 ± 0.2512|0.0519 ± 0.0002 / 0.0521 ± 0.0004|0.0280 ± 0.0003 / 0.0284 ± 0.0003|
|A1-direct|1.2095 ± 0.0614 / 1.2124 ± 0.2620|0.0526 ± 0.0001 / 0.0529 ± 0.0003|0.0292 ± 0.0001 / 0.0295 ± 0.0005|
|B0-x86|54.6079 ± 0.5265 / 54.1291 ± 0.5093|0.1258 ± 0.0005 / 0.1260 ± 0.0006|0.1772 ± 0.0003 / 0.1777 ± 0.0015|
|B0-direct|1.1475 ± 0.1822 / 1.2285 ± 0.2822|0.0600 ± 0.0008 / 0.0596 ± 0.0006|0.0575 ± 0.0008 / 0.0563 ± 0.0002|
|B1-direct|1.2278 ± 0.2833 / 1.2513 ± 0.0272|0.0592 ± 0.0002 / 0.0594 ± 0.0003|0.0564 ± 0.0003 / 0.0567 ± 0.0005|
|B2-x86|54.6797 ± 1.4477 / 56.0204 ± 1.8758|0.1277 ± 0.0022 / 0.1268 ± 0.0013|0.1792 ± 0.0027 / 0.1785 ± 0.0018|
|B2-direct|1.2080 ± 0.0420 / 1.1865 ± 0.0716|0.0597 ± 0.0004 / 0.0607 ± 0.0012|0.0612 ± 0.0008 / 0.0615 ± 0.0007|

Build measures wall time inside a running Python process for parsing the expanded 1.1 source and emitting the seven kernels as assembly, with no assembly cache. It excludes adapter cost, interpreter startup and linking. Runtime uses a separate C caller compiled with GCC -O2 and measured with CLOCK_MONOTONIC_RAW. After one warmup, each sample times 512 passes over 4,096 lanes for each of the seven kernels, then 8,192 passes over skew alone. Inputs are reused, with changing thresholds. Reductions and a final output word feed a cross-variant checksum. The independent oracle tests provide correctness coverage. These numbers characterize a small hot workload on a shared machine. No throughput inference for ARM, larger working sets, the CLI or graphics.

Reproduce from the checkout root with the pilot dependencies and a permitted CPU number.

```sh
python3 -B bench/syntax/timing/audit.py 6 > /tmp/observed.json
```

Compare the groups and hashes with the archive on the same toolchains. Timings and their dispersion will vary.
