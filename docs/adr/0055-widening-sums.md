# ADR-0055 — Widen unsigned sums across byte streams

Date 2026-12-17

Status Accepted

## Context

The next #49 experiment in [ADR-0054](0054-compiler-experiments-and-peer-baseline.md) needs counts above 255, products above 255 and a single answer across reads. Performance work under #47 and instruction costs under #48 require separate measurement.

## Decision

Use `u64=x>127` as a short form of `main(x):u8->u64=x>127`. The [language](../LANGUAGE.md) defines the byte input and unsigned decimal output at EOF. Add a strict unsigned widening arrow to named sums. Preserve input types for all parameters. Widen before evaluating the expression and use the same wide type for accumulation. Compare both widths during edits. Reject widening on maps and reject unsupported stream signatures.

Use SSE2 for standalone byte totals, constant sums and literal comparisons. Keep a portable GCC path, including every widening library, and reject mismatched widths in the direct u32 emitter. Provide separate syscall and C sum drivers. Keep map behavior unchanged. Update the checkout skill, demo, README and roadmap.

## Alternatives

An implicit leading `=` would save two tokens but leave the accumulator type implicit. Widening only the accumulator would give 1 for a single 255 × 255 byte product. The required result is 65,025. On both tokenizers the named example `d(x,y):u8/u64=x*y` used 11 tokens including newline versus 12 for the arrow. Keep the arrow in this experiment to make widening distinct from division. Test agent accuracy before settling this tradeoff. An always-GCC implementation produced correct results but took longer to build and run here.

## Evidence

Run `python3 -B -m unittest discover -s tests -v`. All 33 tests passed including six width pairs, 258 library lengths per route on portable, AVX2 and emulated AArch64, 514 lengths against a guard page, overflow, read and write errors, invalid declarations and ABI edits. The existing typed and operator suites matched their archived outputs. An independent reviewer checked the compiler. Replay `python3 -B bench/widen/predicates.py` for 124,360 calls covering all six relations, both operand orders, every byte literal, three larger values and a shift.

The [peer trials](../../bench/widen/README.md) verified 960 executions including warmups, boundary checks and timed runs. The [ledger](../LEDGER.md) preserves build times, source counts, runtime spread and the manual Rust SSE2 near tie. The full guide grew from 121/120 to 140/139 tokens on o200k_base/cl100k_base using js-tiktoken 1.0.21. No new blind agent trial was run.

## Consequences

The maintainer can replace the direct route independently of the grammar and portable backend. Existing declarations retain their widths. The total wraps modulo 2⁶⁴. General mutable state and mixed-width maps remain open. Next measure alternative vector loops, test unseen tasks and check whether teaching costs justify the syntax.
