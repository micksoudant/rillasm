# Eliminating a loop in a u32 sum

In [the first kernel](cases.rk), `repeat xk=k+1` declares input array x but never reads its elements. Every term is the same. A sum of n such terms equals `n*(k+1)` modulo 2³². The direct AVX2 backend now evaluates that expression once, preserving the original arguments and their order. For n=0 the multiplication yields zero. GCC already eliminated the loop in this example.

The second kernel `control xk=x+k` reads x, so this transformation is inapplicable. Its direct assembly was identical before and after the change. Neither this rule nor this benchmark covers either executable byte filter.

Median nanoseconds per call ± median absolute deviation. The two direct columns use unroll 4 and the GCC column uses the current AVX2 target. The experiment ran on Linux, AMD Ryzen 9 7940HS CPU 4, GCC 16.2.1.

| Kernel | Length | Direct a0cc8f6 | Direct revised | GCC |
|---|---:|---:|---:|---:|
| repeat | 0 | 1.675 ± 0.001 | 1.681 ± 0.003 | 1.677 ± 0.003 |
| repeat | 7 | 1.983 ± 0.097 | 1.682 ± 0.005 | 1.678 ± 0.003 |
| repeat | 32 | 1.891 ± 0.005 | 1.684 ± 0.001 | 1.684 ± 0.005 |
| repeat | 257 | 4.719 ± 0.063 | 1.675 ± 0.001 | 1.674 ± 0.001 |
| repeat | 4,096 | 58.236 ± 0.136 | 1.675 ± 0.002 | 1.675 ± 0.003 |
| repeat | 65,536 | 862.377 ± 1.911 | 1.675 ± 0.005 | 1.668 ± 0.002 |
| control | 0 | 2.094 ± 0.002 | 2.723 ± 0.001 | 1.885 ± 0.001 |
| control | 7 | 2.529 ± 0.004 | 2.952 ± 0.005 | 2.540 ± 0.006 |
| control | 32 | 2.533 ± 0.005 | 2.749 ± 0.006 | 2.957 ± 0.006 |
| control | 257 | 5.320 ± 0.002 | 4.908 ± 0.013 | 10.010 ± 0.004 |
| control | 4,096 | 61.362 ± 0.472 | 62.155 ± 0.497 | 115.306 ± 0.125 |
| control | 65,536 | 1,747.066 ± 4.073 | 1,750.417 ± 3.547 | 1,750.583 ± 1.925 |

For repeat, the ratio of direct medians reaches 34.8× at 4,096 and 514.8× at 65,536. This closes a specific gap with GCC. The short control timings differ even for identical code at different addresses. Link layout, call overhead, CPU state and measurement conditions affect these numbers.

## Replay

From the repository root with Git history including [the baseline](https://github.com/micksoudant/rillasm/commit/a0cc8f6b201e63157d56f5b9a2c3ac3601490b81), Python 3.10+, Linux x86-64 AVX2, GCC and an executable temporary directory, run the following. Choose an available core if CPU 4 is unavailable.

```sh
python3 -B -m unittest discover -s tests -p test_invariant.py -v
taskset -c 4 python3 -B bench/invariant/measure.py
```

[The driver](measure.py) reads three trusted compiler modules from the pinned baseline through Git and runs them in a temporary directory. It links distinct symbols for all three variants into one C program. [The caller](caller.c) checks nine scalar inputs per length against independently computed unsigned sums. It calibrates repetitions per variant with warmup batches up to a 2 ms threshold, then rotates the execution order for 12 batches. Each timed call receives a changing scalar. Batch timing includes the caller loop, scalar generation, indirect call and checksum. It excludes compilation, linking, I/O and process startup. [Raw timings and digests](result.json) preserve this run.

## Cancelling an input that appears twice

The [new input](cancel.rk) computes `repeat xk=(x+(k+1))-x`. For each unsigned x and k, reduction modulo 2³² makes the result equal to k+1 even if either addition overflowed. Cancelling x exposes the existing invariant reduction. The original calling convention and the [caller](caller.c) are unchanged. Replay against b9347e0 with `taskset -c 4 python3 -B bench/invariant/measure.py --cancel`. The [12 batches](cancel.json) use the same calibration and validation above.

| Kernel | Elements | Direct before | Direct revised | GCC revised |
|---|---:|---:|---:|---:|
| repeat | 4,096 | 116.83 ± 1.06 | 1.70 ± 0.003 | 1.69 ± 0.006 |
| repeat | 65,536 | 1,990.11 ± 4.17 | 1.70 ± 0.005 | 1.69 ± 0.002 |
| control | 4,096 | 61.81 ± 0.41 | 62.70 ± 0.80 | 116.64 ± 0.74 |
| control | 65,536 | 1,757.45 ± 3.46 | 1,763.98 ± 8.67 | 1,776.06 ± 15.21 |

Values are ns per call, median ± MAD. The synthetic repeat case changes from a full scan to a constant-time answer. The control still reads every element. Its medians increased slightly. Neither result predicts gains for the two byte filters.
