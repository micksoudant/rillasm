# ADR-0093 — Evaluate simplified byte expressions in Rust for offline review

Date 2026-12-20

Status Accepted

## Context

The [human review requirements](0091-human-review.md) call for a deterministic view of compact agent programs. The worked ROT13 diagram was hand-authored. The [Rust migration](../ROADMAP.md#compiler-migration-to-rust) needs a small and auditable place to check semantics while the Python compiler remains authoritative.

## Decision

Keep an [opt-in experiment](../../bench/byte-review/README.md) outside the compiler and CLI. Use the existing parser for one byte map or widened sum and evaluate each node in safe Rust for all 256 inputs. Export deterministic JSON, text and interactive offline HTML with original source, whole-line locations, typed operations and exact differences. Pin each snapshot to its source and tools by digest. The experiment neither replaces a compiler stage nor changes the 2.x contract.

## Alternatives

Maintaining a second grammar would introduce independent precedence and typing decisions. Running native code to generate a report would require trusting the reviewed program and would hide intermediate values. The earlier hand-built chart remains useful as a worked example with assembly, but its decisions cannot be reused for new expressions.

## Evidence

On Linux x86-64 with Python 3.14.10 and rustc 1.100.1, the [seven experiment checks](../../bench/byte-review/test.py) passed. The checkout at 8c93af9 had identical compiler, launcher and demos to v2.1.0. Native x86-64 objects built from the archived tag, the Rust evaluator and independent expectations agreed on ROT13, posterization, count and energy for every byte. The generated corpus covered 18 binary operations, two widths and four seeded cases each, with a select in every expression. All 36,864 output comparisons passed. Negative cases included invalid inputs, an incompatible comparison, forward references, an oversized literal and division by zero. Two input directories gave identical HTML, JSON and text with the same evaluator binary.

The independent reviewer flagged loss of source conditions during simplification. Mark the representation and location precision explicitly and show old and new results per changed input. Browser checks in headless Chromium switched views and changed input on both pages. The ROT13 example showed 82 mapping to 69. Changing x>127 to x>=127 changed only byte 127 from 0 to 1. The [ledger](../LEDGER.md) records the suite run.

## Consequences

The parser can remove a conditional or reverse a predicate before export. IDs identify occurrences inside one graph. The viewer cannot establish original evaluation order, exact expression spans or correspondence with machine branches. Snapshots have no automatic stale-file detection. The tool requires a trusted evaluator binary. Remove the experiment directory to roll back the implementation. No default dependency changes.

Next, preserve typed operations before simplification and compare both stages on reduced examples. Require independent human walkthroughs and planted-error trials before claiming comprehension gains. Build cost, navigation cost, runtime and token savings remain unmeasured. Keep the release sequence unchanged.
