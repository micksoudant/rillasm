# Alpha 10 · Fast byte distances without a new operator

Two independent authors wrote `u64=(x>37)*(x-37)+(x<37)*(37-x)` on [alpha 9](https://github.com/micksoudant/rillasm/tree/a864ec5318af5ed6498fb12d4afe9f7451b485eb). A matcher limited to a conventional conditional or max-minus-min would have missed both. We tested whether the compiler could prove equivalence, whether the machine code was faster, and whether a shorter guide helped authors. See [ADR-0084](../../docs/adr/0084-byte-distance.md) and the [ledger](../../docs/LEDGER.md).

## Correctness

A pure one-input byte stream has exactly 256 possible lane inputs. After validation and simplification, evaluate `f(0)` to infer a possible reference `k`. Require a byte reference and `f(x) == abs(x-k)` for every other byte, using the existing unsigned constant evaluator. Limit this proof to 31 nodes to bound compile work. Preserve the specialized paths for ordinary sums, squares and supported predicates. Reject unsupported cases in direct mode and keep the GCC fallback in automatic mode.

SSE2 `psadbw` against a broadcast byte computes two exact partial sums per vector. Accumulate in 64-bit lanes and combine modulo 2⁶⁴. Differences in the tail lie between −255 and 255 so a 32-bit conditional negation suffices. No extra reads are needed. Both x86-64 targets use this path.

The independent [domain test](domain.py) compiles 256 entries and checks 65,536 byte/reference pairs at lengths 1 through 31, plus 4,096 unaligned buffers up to 131,091 bytes. The [suite](../../tests/test_widen.py) guards the end of the buffer with an inaccessible page, checks both target choices, and tests incorrect branches, a mismatch at only one byte, malformed inputs and the size cap. An early cap fixture used additions and subtractions that the optimizer correctly cancelled. The final fixture retains more than 31 nodes after simplification.

## Identical-source comparisons

Linux x86-64, Ryzen 9 7940HS, GCC 16.2.1, Python 3.14.10. Logical CPU 10. Run `build` in fresh processes and execute the default binaries with 16 MiB of repeated byte values 0–255 on stdin. Check the exact output before timing and each timed output against a Python oracle. Alternate order within pairs. Report median milliseconds, with 8 build pairs and 12 whole-program pairs. Timing includes startup and stream I/O. Both compiler versions saw the same source per row.

| Expression | Build before → after | Run before → after | Ratio of runtime medians |
|---|---:|---:|---:|
| `(x>37)*(x-37)+(x<37)*(37-x)` | 105.29 → 48.10 | 17.02 → 3.59 | 4.74× |
| `x>37?x-37:37-x` | 136.49 → 45.88 | 13.97 → 5.03 | 2.78× |
| `max(x,37)-min(x,37)` | 108.31 → 41.52 | 8.04 → 3.61 | 2.23× |
| `x>127` | 42.00 → 44.15 | 4.08 → 4.05 | 1.01× |
| `x>187?x*x:0` | 105.50 → 105.88 | 6.72 → 6.72 | 1.00× |

The first three candidates produced identical binaries despite the timing variation. Their old executables used GCC and the C stream driver. The new executables use direct assembly and the native driver. Both controls retained identical bytes. [Measurements](measurements.json) store elapsed ms, process-tree CPU ms and maximum resident KiB. The [summary](summary.py) shows min, median, max, ratio and pairs won. No second hardware sample.

The [in-process harness](kernel.c) separately calls the comparison-mask kernel on the same unaligned data. With 12 alternating pairs of batches, the median for 65,536 bytes fell from 54.31 to 1.22 µs. A single byte rose from 1.45 to 2.09 ns. These hot repeated calls exclude I/O and do not predict whole-program throughput. [Exploratory assembly variants](short.py) tried a one-byte shortcut, skipping vector setup below 16 bytes, and four-way unrolling. The first two harmed longer calls. Unrolling helped at 64 and 65,536 bytes and hurt every smaller tested length. Keep the compact loop. The [raw variants](short.json) compare against the candidate within each series, in ns per call, and need replication before any policy change.

## Fresh authors

Each of 20 independent sessions saw the [brief](brief.txt), one guide and one task. The harness accepted at most three drafts, compiled each into an executable and checked 17 sizes including zero, vector boundaries and driver block boundaries. Every [draft and response](trials.json) is retained. The suffix identifies GPT-6.3 Astra (1) or GPT-6.2 Sol (2). The [replay](replay.py) checks every recorded reply and builds every final submission with the candidate. All twelve distance submissions across the three conditions reached direct assembly and produced one binary per reference.

| Condition | Tasks | First try | Eventual | Final source | Counted cost |
|---|---|---:|---:|---:|---:|
| A · Alpha 9, kernel guide | levels, mid | 4/4 | 4/4 | 69 | 1,121 |
| B · Alpha 10, kernel guide | levels, mid | 2/4 | 4/4 | 72 | 1,301 |
| C · Alpha 10, stream guide | levels, mid | 4/4 | 4/4 | 52 | 928 |
| B · Alpha 10, kernel guide | clip, power | 2/4 | 4/4 | 40 | 1,336 |
| C · Alpha 10, stream guide | clip, power | 4/4 | 4/4 | 42 | 918 |

The [levels](levels.txt) authors motivated recognizing masks. [Mid](mid.txt) used a new reference. With the same guide, four A submissions succeeded immediately whereas two B sessions needed repairs before the backend could run. Authors asked about numeric predicates and distinguishing library declarations from stdin entries. All five failed drafts in B came from Sol sessions. We condensed the stream instructions, labelled the entry points, stated comparison results and showed a conditional sum. [Clip](clip.txt) and [power](power.txt) were reserved until the guide was frozen. Both models completed both on the first attempt with the new card. Authors still asked about arithmetic precedence and widening. The power programs used an extra token each.

The [counts](tokens.txt) include the guide, common brief, task, standardized shell commands reconstructed with every submitted draft, and public replies. They exclude directory prefixes, tool metadata, reasoning and final feedback. Source is already inside the submitted commands and is counted once. On all eight matched B/C sessions the o200k totals were 2,637 → 1,846 and cl100k totals were 2,630 → 1,838. Retrying inflates that difference. Comparing only the four A/C pairs with no retries gives a 17.2% reduction on o200k. Guide selection was supplied by the experiment. Loading both guides would lose the routing benefit. This is a small trial with one session per model and task per condition.

The [control program timings](guides.json) compare B and C answers for clip and power on 4 MiB. Six fresh build and ten run pairs per author, same compiler. Median runtime ratios ranged from 0.90× to 1.05×. The slowest ratio was a byte-identical clip pair. These runs show variability and do not establish a performance effect from guidance.

## Replay

Set `BASE` to the pinned alpha 9 checkout. Use Node 26 and js-tiktoken for counting. Change affinity if CPU 10 is unavailable. The timing scripts print JSON. The summary reads the checked-in measurements. Retire the four tasks for future blind testing.

```sh
python3 -B bench/alpha10/domain.py
python3 -B bench/alpha10/replay.py "$BASE/rill"
node bench/alpha10/count.cjs
taskset -c 10 python3 -B bench/alpha10/compare.py "$BASE/rill"
taskset -c 10 python3 -B bench/alpha10/guides.py "$BASE/rill"
taskset -c 10 python3 -B bench/alpha10/short.py
python3 -B bench/alpha10/summary.py
```
