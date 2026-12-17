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
