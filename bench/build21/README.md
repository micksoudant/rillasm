# What does one compiler process save?

On two small projects from the [matched trial](../matched21/README.md), keeping one v2.0.0 batch open for six requests took about 178 ms, including launch and shutdown. Separate RillASM invocations took about 310 ms. The batch protocol already exists in 2.0.0. These measurements do not show a new compiler speedup.

## Stage profile

The [driver](run.py) exports `9c8048e` to two clean directories and runs prepare in one. Each stage 3 clean build produces two objects. The stage 4 edit rebuilds only credits. Both stages check hashes and run the independent caller outside timing. A new batch is launched per stage. Against single commands, batching won 31/32 clean pairs and 7/32 single edits. The one-time prepare observation was 57.42 ms. See [samples](samples.json) and the [ledger](../../docs/LEDGER.md) for medians, dispersion and losses.

The [instrumented Python command](trace.py) replaces the launcher, imports subprocess separately and wraps the source reader, parser, C emitter and subprocess call. Each wrapper is called once per object. Median reading, parsing with checks and emission each took under 0.21 ms. GCC took 26–33 ms and unprepared frontend imports 13–15 ms. Remaining time includes process setup, driver work, staging, instrumentation and teardown. It cannot isolate interpreter startup. Traces are separate from regular command timings.

## Sequence

The [second driver](sequence.py) uses the same unprepared compiler and adds a full sequence. First build both objects. Recompile unchanged credits, compile edited credits, reject a malformed first character and compile repaired credits. The last three writes preserve file size and modification time. Rebuild requests are explicit. This tests rereading bytes and continuing after an error. It measures no dependency discovery, receipt lookup or stale-file protection. Requested outputs are removed before each stage. The successful credit hashes must change across the edit and both object hashes must match clean builds. The invalid request must leave no new object. A batch that saw an error must still exit with failure after the successful repair.

| Recipient and process lifetime | Clean ms | Edit ms | Total ms |
|---|---:|---:|---:|
| 7 · one per object | 110.44 ± 4.54 | 59.52 ± 1.70 | 309.66 ± 7.30 |
| 7 · one batch per stage | 89.13 ± 9.07 | 60.31 ± 1.87 | 296.12 ± 14.48 |
| 7 · one batch throughout | 77.40 ± 1.68 | 32.86 ± 2.32 | 177.26 ± 1.94 |
| 8 · one per object | 109.76 ± 1.66 | 59.59 ± 0.85 | 309.66 ± 4.92 |
| 8 · one batch per stage | 86.97 ± 1.74 | 61.69 ± 3.24 | 297.19 ± 6.51 |
| 8 · one batch throughout | 79.22 ± 1.50 | 31.89 ± 0.66 | 178.67 ± 4.27 |
| 9 · rustc per object | 79.33 ± 2.71 | 44.31 ± 1.42 | 226.38 ± 5.11 |
| 12 · rustc per object | 78.53 ± 1.61 | 44.28 ± 1.07 | 225.59 ± 6.50 |

[Raw rounds](sequence.json) include every phase. Median ± median absolute deviation across eight rotating and reversed rounds after warmup. Total is the sum of five measured intervals per round. It includes process launch, request serialization, flushing and responses plus shutdown on the last job in a batch. For live batches the cost of termination falls on repair. Exclude source writes, output removal, linking and verification. Compiler-only comparisons against Rust use optimized 2021 library objects on x86-64, abort on panic, fresh rustc processes and equivalent authored work. They do not measure Rust incremental mode or a persistent Rust compiler. Rust recipients 9 and 12 produce identical final objects.

## Replay

From a Git checkout with the v2.0.0 history on Linux x86-64, Python 3.10+, GCC, GNU tools and optimized rustc, choose a valid CPU and keep assertions enabled.

```sh
taskset -c 10 python3 -B bench/build21/run.py > /tmp/profile21.json
taskset -c 10 python3 -B bench/build21/sequence.py > /tmp/sequence21.json
```

The recorded host used Python 3.14.10, GCC 16.2.1 and rustc 1.100.1. The checks require the original final object hashes, so different toolchains may fail before timing. Each repetition uses warm filesystem caches. No runtime, peak memory or power conclusion follows.
