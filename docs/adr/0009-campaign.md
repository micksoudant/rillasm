# ADR-0009 — Compare the full portfolio before blind evaluation

Date 2026-12-17

Status Accepted

## Context

The owner requested a longer optimization campaign followed by independent reconstructions with only the packaged language, and periodic independent review of the queue, language and evaluation itself. Commit 369c7dd is the frozen 0.2 baseline.

## Decision

Promote the application portfolio (issues #6–#14) for this campaign. Keep #4 and #5 separate. Start with shared language support, then integrate related workload groups with separate tests. Compare existing demos against 0.2 on the same host. Compare new workloads with independent originals, declaring narrower scopes and slower cases explicitly. Track authored tokens separately from mechanically compacted source. Review at planning, implementation and evaluation boundaries. Log findings here and in follow-up records.

Freeze the final skill before issuing identical task descriptions to independent agents with no inherited conversation. Give them only the assigned skill folder, task and writable scratch directory. Keep the oracle and repository out of the brief. Measure submitted source, compile and repair attempts and held-out correctness. Record any limits on isolation and token accounting.

## Alternatives

Using agents who optimized the compiler would leak task knowledge. Blind reconstruction before the skill is ready would measure an older interface. Ranking only by the best microbenchmark would conceal slower applications. Independent reviews are advisory, with reproducible tests deciding which changes ship.

## Evidence

Baseline source archived locally from 369c7dd. All nine reference workflows have local tools or a Java runtime. Reviewers were asked to check queue order and the language separately. Subsequent entries will record actual outcomes.

## Consequences

The earlier portfolio ordering is advisory. Accepted work stays integrated on private main under ADR-0007. A reference comparison is scoped to the documented workload, not full compatibility with an entire application.

### 2026-12-17 — Reviews and first integrations (#6–#10)

Two independent planning and language reviews recommended testing every fenced example, comparing against historical compact source, tracking linked code size, and probing scalar output and vector code. Adopted all four. Corrected the reserved `first` example, checked printf/flush errors, bound optind/optarg through runtime helpers, fixed typed comparisons, integer truth and the text iteration lifetime. Used untyped u64 parameters on ordinary functions, ranges, byte iteration, structured LF blocks, slurp, numeric output, checked little-endian transfers, repeating copies, modular multiplication and bounded string operations. Kept new library names shadowable to preserve existing user code.

Lowered byte masks using SSE2 and AVX2 movemasks, with VBMI and generic fallback paths. Added interval matching and garbage collection of unused executable sections. An experimental hand-edited shared entry point for Base64 reduced code size in review, but rewriting arbitrary target-specific entry points without typed call analysis risks mixing incompatible ABIs. Defer that optimization.

A second review found input-size-dependent field parsing, long-input memory growth, missing P1 comments, and the empty grep case. Replaced the input-sized field bitmap with checked intervals. Added `records(n)` to retain complete lines across reads. Memory now grows with the longest record. Filter literal matches by their last byte, accept empty patterns, and handle P1 comments. Probed every byte in the local default C locale and found GNU wc treats 160 as whitespace too. This benchmark assumes POSIXLY_CORRECT is unset.

All 29 tests passed. [Benchmarks](../../bench/portfolio.json) compare wall times and linked text using [the harness](../../bench/portfolio.py). The regular-file test showed 3.37× for word counting, 4.66× for RGB transpose, 7.82× for PBM Life, 1.19× for field selection and a tie for literal search. [Earlier runs](../../bench/before-streaming.json) were slower on cut and grep. Reruns vary with system load. Only the scoped modes in the campaign are claimed, with one C-locale input, one non-newline literal, P6 RGB8 transpose, a single P1/P4 generation and one-byte field delimiters. All demos use the optional skill's compiler directly.

### 2026-12-17 — Complete the scoped application set and compare builds

A methods review caught an invalid LZ4 terminal sequence, factor option and delimiter differences, and an unverified timing loop. Required five trailing literals after a match, accepted GNU-style -h position and leading plus signs, supported blank field separators, rejected duplicate field lists, and made every timed sample check status and output outside the clock. Exclude LF delimiters for cut. Captured raw samples, lengths, hashes and median absolute deviations. Retain the [earlier](../../bench/portfolio.json) and [updated](../../bench/current.json) results.

Added four standalone applications for #11 through #14. The LZ4 reader implements [independent frames](https://github.com/lz4/lz4/blob/dev/doc/lz4_Frame_format.md), [block decoding](https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md) and [XXH32](https://github.com/Cyan4973/xxHash/blob/dev/doc/xxhash_spec.md) in RillASM. It buffers compressed input, checks optional sums and may emit data before detecting a bad final checksum. Factor uses unsigned 64-bit decimals, [seven Miller–Rabin witnesses](https://tamnd.github.io/brain/programming/algorithms/18/18.19/), bounded Pollard rho and sorted output. Invalid tokens set a nonzero result. Retry exhaustion can fail. The [T.81](https://www.w3.org/Graphics/JPEG/itu-t81.pdf) grayscale demo targets baseline sequential, single-component, single-scan 8-bit Huffman JPEG, no restarts, up to 100 million pixels, with [integer IDCT rounding](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/main/src/jidctint.c). These are scoped experiments, unsuitable as hardened validators for untrusted files.

A codec reviewer suggested batch GCD with replay, skipping non-candidate factors, a constant-output JPEG block path, amplitude lookup, a checked lookahead and direct word transfers. Adopted those changes with unaligned memcpy on little-endian hosts and the bytewise fallback elsewhere. The [initial](../../bench/before-more.json), [intermediate](../../bench/batched.json) and [updated](../../bench/more.json) groups were separate sessions. Semiprime batch median fell from 45.01 to 6.17 ms and textured Q90 from 22.36 to 12.53 ms. GNU and djpeg still won those two cases. LZ4 was faster for all three data classes. Compare within each row. This is no proof of a performance ceiling.

Weather uses integer tenths, up to 10,000 UTF-8 keys of 1–100 bytes and Java lexical order. See [1M](../../bench/million.json) and [1B](../../bench/billion.json) with [upstream Java sources](https://github.com/gunnarmorling/1brc/tree/main/src/main/java/dev/morling/onebrc). First rejected the royvanrijn worker after a JVM crash on the small fixture. Replaced it with gonix. Discarded the first large run because LC_ALL=C replaced accented names with question marks on Java stdout. C.UTF-8 fixed this. On one core all three hashes agreed for 1,000,000,000 newly generated rows. Before the word-transfer optimization Rill took 27.89 s, gonix 13.16 s and baseline 108.17 s. Another-core 14.41 s probe of the new lowering matched the same hash. Keep it separate from paired results. Fresh JVM startup matters, especially on 1M rows. File-backed mapped pages count toward resident memory. Keep multicore scaling open.

The build reviewer isolated x86 header parsing time. Use emmintrin.h on baseline, a narrow GCC 16 shim on VBMI native and dispatch paths, and standard headers on other compilers. Keep the full-header option through RILL_FULL_INTRINSICS for C cross-checks. Added chunks, count, pick, decimal formatting, condition diagnostics and support for nested conditional tests. Hoist repeated additions in modular sums and fold simple loads into AVX2 additions. Updated the two demos, line counter, skill and examples. Version 0.2.1 leaves modules and AArch64 to the next milestone. The skill is self-contained and has no separate MCP server. All 34 tests passed. GNU decode matched 2,360 cases, plus 48 sanitizer round trips on each codec path with leak checks disabled.

Record Rust and Go as explicit comparison targets for clean builds, source size, runtime and correctness. Normalize workload, input and compiler targets. The owner wants an ongoing evidence ledger, deferring sales material. Revisit the queue, language, implementation and ledger with independent reviewers after each workload wave and frozen trial. Retain negative results. No public release or external distribution.
