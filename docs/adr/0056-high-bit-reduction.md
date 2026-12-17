# ADR-0056 — Reduce the high bit of each byte directly

Date 2026-12-17

Status Accepted

## Context

The first stream counter in [ADR-0055](0055-widening-sums.md) uses general unsigned comparisons. The independent compiler review suggested two alternatives for #47. Distinguish the cost of counting in memory from processing an entire file.

## Decision

Use an SSE2 word shift followed by a byte mask when the comparison partitions the input domain at 128. Each resulting byte is zero or one. Lower a byte shifted right by seven to the same loop, including equivalent masked distances and division by 128. Complement the total when counting the low half. Keep the general comparison path for other bounds and equality tests. No syntax or interface change.

## Alternatives

Clamping a saturated difference to one saves a mask operation. It also made several short tails slower in the [probe](../../bench/widen/loop.json). Masking high bits and shifting only after summation would require an explicit bound to prevent intermediate overflow in arbitrary exported calls. Per-byte masking avoids that dependency. A short-input dispatcher would add branching for a small observed loss on one full vector.

## Evidence

Run `taskset -c 6 python3 -B bench/widen/loop.py` and `taskset -c 6 python3 -B bench/widen/paired.py` with history including 369e646. The [report](../../bench/widen/README.md) includes the observed tradeoffs, two loop trials, a matched executable test and updated peer samples. In the repeated loop trial, 65,536 bytes took 1,169 versus 1,491 ns. Exactly 16 bytes took 1.93 versus 1.52 ns. The file-level difference was smaller than the observed variation.

All 34 unit tests passed, including equivalent and ineligible expressions. The [independent oracle](../../bench/widen/predicates.py) passed 124,360 calls with direct emission for all cases. The benchmark verifier checks the first two trials against the archived compiler and the new trial against the revised checkout.

## Consequences

The maintainer can revert this change without changing programs or their results. The preferred assembly is measured on one host. Replicate on other CPUs before making broader claims. The larger-loop improvement does not establish a faster end-to-end application.
