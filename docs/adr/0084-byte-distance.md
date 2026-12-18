# ADR-0084 — Prove byte distances and route stream tasks to a smaller guide

Date 2026-12-18

Status Accepted

## Context

The [native-first direction](0083-callback-order.md) calls for faster code on realistic fresh submissions. Two baseline authors produced the same comparison-mask sum of absolute differences. A conditional-only recognizer would miss both. Agents also confused library definitions and complete stdin programs. These experiments address [milestone 10](https://github.com/micksoudant/rillasm/milestone/10) and issues #46–51.

## Decision

Use an exhaustive equivalence check for small, validated, pure, unsigned single-byte stream reductions in `compiler/sum_x86.py`. Infer a candidate reference from the first value, then require exact agreement on all inputs. Reuse existing unsigned constant semantics. Reject trees over 31 simplified nodes from this proof to bound the work. Emit SSE2 `psadbw` against a broadcast reference and handle the scalar tail using 32-bit differences. Keep ordinary sums, squares and comparisons on their existing paths. Keep GCC for unmatched expressions in automatic mode.

Offer [STREAM.md](../../skills/rillasm/STREAM.md) as the sole authoring card for stdin-only tasks. Preserve the general kernel instructions for library authors. Update the CLI, version checks, README, language reference, tests, ledger and roadmap for 2.0.0-alpha.10. Preserve agent drafts, failures, measurement code and raw results.

## Alternatives

Matching a few source shapes misses author answers such as `(x-128)*(2*(x>127)-1)`. A dedicated operator would add vocabulary for an operation existing expressions can already represent. The finite proof is specific to one byte and does not scale to arbitrary wide inputs. Do not extrapolate its cost to other domains.

The [assembly experiment](../../bench/alpha10/short.py) found no simple improvement across lengths. A one-byte shortcut gave a small win there and a large regression on longer calls. Four-way unrolling had the opposite tradeoff. Keep these exploratory variants out of the compiler until a separate trial controls for alignment, workload mix and target.

## Evidence

Run the [reproduction commands](../../bench/alpha10/README.md#replay) and `python3 -B -m unittest discover -s tests -v`. All 162 tests passed. The domain check covered all byte/reference combinations, scalar and vector lengths, and unaligned buffers. Guard-page tests, invalid programs, near misses, both x86-64 targets and the cap cover the selection boundary. Independent review checked the scalar range, accumulator width, unsigned evaluation and calling convention.

The [ledger](../LEDGER.md) records 20 fresh authors, including five failed drafts. On the same compiler, the 59-token stream card reduced measured o200k costs from 2,637 to 1,846 across eight matched sessions. The comparison-mask program processed 16 MiB 4.74× faster and built 2.19× faster by ratio of medians. Peak gains in the in-process kernel do not describe the complete application. Two controls emitted unchanged binaries. High-bit control builds rose 5.1% and one-byte calls regressed 44.1% for the optimized distance expression.

## Consequences

The fast path needs no new syntax. Guide selection must happen before loading either guide to realize the measured benefit. Trials did not measure automatic routing. The proof depends on validation and on the complete semantics of unsigned constant operations. Revisit it when adding operators. Test width guidance and native application costs next, independently of prior programs.
