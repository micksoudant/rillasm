# ADR-0004 — Require reproducible evidence for performance claims

Date 2026-12-17

Status Accepted

## Context

Performance depends on the processor, input and output path. Optimizing a candidate and reporting its best run alone biases the result.

## Decision

Validate results first. Compare separate implementations with equivalent behavior. Include multiple lengths, empty input, wraparound, invalid data and tails. Report medians and dispersion, startup and I/O treatment, commands and machine. Keep raw samples. Use separate tests for source tokens and whole-agent cost. A slowdown is evidence too.

## Alternatives

Instruction counts alone miss cache and I/O effects. Timings with discarded output isolate some costs, so pair them with materialized output tests. A finite experiment can bound the tested choices but cannot prove a global optimum.

## Evidence

See [measurements](../../MEASUREMENTS.md), [samples](../../bench/results.json) and [the C control](../../bench/factored.c). Removing repeated subtraction fixed the early squared-distance slowdown. Factoring an invariant multiplication out of a wrapping sum narrowed the observed checksum advantage from 1.61× to 1.27× at 4096 elements when applied to the C control too.

## Consequences

Results belong to the stated workload. Before changing defaults, test a fixed configuration against the reference on additional data. A failed check blocks integration until resolved or explicitly scoped out in a successor.
