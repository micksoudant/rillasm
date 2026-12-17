# Station aggregation

Use the repository root, [benchmark prerequisites](../README.md), Python 3.10+, Node with js-tiktoken, GCC, binutils and the [ARM tools](../../docs/PLATFORMS.md). Use available CPU IDs. Rerun timing without concurrent work for a local comparison.

```sh
python3 -B bench/stations/sample.py
python3 -B bench/stations/check.py
python3 -B bench/stations/tokens.py
taskset -c 2 python3 -B bench/stations/run.py
taskset -c 6 python3 -B bench/stations/run.py
python3 -B tools/check_evidence.py
```

The [profile](profile.json) samples the frozen [record version](records.rill) with a 1 ms CPU timer and debug line information. Unknown addresses are counted. The high unknown fraction limits attribution. To reproduce the separate syscall measurement, build records.rill and [the app](../../apps/weather.rill), generate a file with the historical bytes from inputs() in [run.py](run.py), then use `strace -c -e write,read ./exe historical > result` on each. Compare the output files. This is diagnostic only.

The [checks](check.json) run both revised implementations on x86-64 and AArch64 under QEMU. The [independent oracle](check.py) sorts by UTF-16BE bytes, computes means with floor division after adding half a unit, and checks all output bytes. It covers unterminated input, distinct embedded NULs, signed ties, all 1,999 tenths, 10,000 maximum-length names and 108 placements across the 256 KiB boundary. Malformed tests require status 1 and empty stdout. The separate record-reader probe checks exact reassembly and complete lines with 11 starting capacities. UTF-8 validation is compared to strict Python decoding, including every possible one- and two-byte input and all code points encoded with surrogatepass. The [token report](tokens.json) covers whole files. The [script](tokens.py) requires identical assembly per target across authored, compact, shortened ASCII and shortened Han versions.

[First session](timing.json) and [repeat](repeat.json) use a fresh process, regular-file stdin and stdout, one warm-up, then 11 shuffled samples per case. Check exit status and output hash every time. Match each fixture against the Python oracle. Clean CLI builds get one warm-up and seven shuffled samples. Collect peak RSS separately with the small [launcher](../jpeg/rss.c). CPU 2 overlapped a Java process on another core. CPU 6 repeated without that workload. Historical matches [the migration fixture](../migrations.json). Short and same_ends are development distributions. New_mixed and new_middle use new seeds and new names, including 100-byte shared-endpoint names.

| Stage | What changes |
|---|---|
| baseline | [Previous application](baseline.rill) at 41d009a |
| records | [Previous project version](records.rill) at 41d009a |
| batch | Only enable buffered output in records |
| checked | Mix interior words and validate UTF-8, CR and LF on insertion |
| current | [Application](../../apps/weather.rill) also uses the shorter temperature parser |
| project | [Example](../../examples/projects/weather.rill) uses one general comparison in place of special short-key equality |

For [one billion rows](billion.json) follow the [JDK 21 instructions](../README.md) using bench/weather.py. Five fresh processes read the same generated input. The RillASM portable target is current, then baseline and records. Gonix is an optimized Java entry and original is the Java reference. The JVM starts inside the timing. One sample per program on a shared machine, in fixed order. Another compilation and benchmark session on different cores overlapped this run. The report retains wait4 peak RSS, which can include the Python launcher's footprint and mapped pages. Use the small launcher results above to compare RillASM memory. Do not compare independent randomized billion-row runs as paired trials.

The app accepts up to 10,000 distinct 1–100 byte UTF-8 names without CR, LF or semicolon, then a semicolon and signed tenths with an optional minus sign, one or two integer digits and one fractional digit. Lines end with LF except for an optional final LF. Aggregates use signed 64-bit arithmetic for the scoped billion-row workload. Embedded NUL is data. Hashes choose the initial probe, and equality checks the complete key. The hash has no adversarial complexity guarantee. The record reader may grow for a very long unterminated line.
