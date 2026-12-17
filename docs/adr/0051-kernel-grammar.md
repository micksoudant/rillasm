# ADR-0051 — Complete the standalone kernel grammar with named typed signatures

Date 2026-12-17

Status Accepted

## Context

The owner wants the basic syntax complete before expanding the development stack. [ADR-0049](0049-compact-kernels.md) covered a narrow u32 spelling. One letter per array, an implicit output and a single scalar cannot represent many existing 1.1 kernel interfaces. A stable calling convention and an expressive fallback matter even for rarely used declarations.

## Decision

Define completion here as coverage of the existing standalone 1.1 map and sum kernel operations, element types and ordered signatures. Keep grouped declarations unchanged. Add one explicit form in the [same frontend](../../agent/kernel.py) with a parenthesized argument list and a required common width. A name is an input array, `$name` a scalar and `!name` the one map output. Prefixes appear only in declarations. Preserve arbitrary positions, multiple broadcast scalars, unused inputs and scalar-only or constant output fills. Enforce the single width across every argument and result. Support the six existing widths, nonnegative decimal, hex and binary integers and decimal floating literals. Keep checked 1.1 lowering. Compare the entire expanded interface with the authored one and map diagnostics back to source lines.

Publish the [grammar, compatibility rules and limits](../../agent/KERNEL.md). Keep [the small grouped card](../../skills/rill-k/SHORT.md) from [ADR-0050](0050-kernel-teaching.md) and add a single typed example to the combined checkout skill. Freeze the [one-shot mixed check](../../bench/basics/skill/README.md) independently of the earlier teaching study. This addresses [#48](https://github.com/micksoudant/rillasm/issues/48) without replacing the installed general skill or changing 1.1 programs.

## Alternatives

Inferring scalar roles from names can silently change an interface during a rename. Extending grouped letters with more reserved characters consumes input names and confuses existing programs. A width per argument permits meaningless mixtures that the backend cannot lower. A new default parser and general-purpose application syntax remain premature.

## Evidence

The [u32 matrix](../../bench/basics/README.md) covers 392 ordered binary compositions and 92 select cases as both sums and maps. All 993,168 caller checks passed. The [six-width tests](../../bench/basics/typed/README.md) matched headers, trees, routes and assembly, passing 8,736 numerical checks on four routes. Independent review exercised 144 declaration permutations and 432 changes to argument roles. The compact regression suite covers malformed signatures, aliasing of output paths, type boundaries and mixed source positions. A review flagged inaccurate float error locations. Out-of-range float literals now report the original token. The archived operator probes, motion demo and earlier ternary work retain their paired behavior.

After adding types, two motion runs had over 8% direct build overhead. Deferring the general CLI import for standard output reduced the direct gap to about 2.6% / 2.3%. Keep both timing archives and their sample dispersion. The [teaching comparison](../../bench/teaching/README.md) had different coverage from the revised combined skill. The combined check freezes a fresh task and four compiling negative controls on three routes before recruitment.

## Consequences

The [ledger](../LEDGER.md#unsigned-32-bit-operator-coverage) preserves bounded evidence. The kernel layer intentionally has no calls, general control flow, mixed-width operations, widening accumulators, signed or arbitrary vector instructions. A u8 count wraps after 255. Backend register limits still apply and compile-time nesting is finite. Use ordinary RillASM for programs outside this domain. The [wider protocol](https://github.com/micksoudant/rillasm/issues/46) remains open before any default promotion.
