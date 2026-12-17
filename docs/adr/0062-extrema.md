# ADR-0062 — Recognize unsigned min and max and remove redundant clamps

Date 2026-12-17

Status Accepted

## Context

All four initial handoffs in [ADR-0061](0061-expression-edits.md) attempted `min`. The compiler recognized unsigned extrema only after detecting a ternary. Issues #46, #47 and #48 concern correct agent output, direct code and teaching cost.

## Decision

Parse `min(a,b)` and `max(a,b)` as unsigned operations. Preserve identifiers with those names when used as inputs. Check both operands before simplifying. Keep the existing ternary syntax. Canonicalize constants to the right, fold constants, eliminate repeated operands and simplify comparisons against the limits of the computation type. For widening, use the smaller unsigned input bound for direct loads, scalars and products of two unmodified inputs. Share these rules across targets and ternaries. Use `min(x,k)` in the library demo.

## Alternatives

Teaching only the ternary avoids grammar changes but repeats operands. A separate clamp operation supplied no consistent saving in the small examples. Dollar-prefixed expressions and explicit casts duplicate declaration information. The second guide clarified plain names and automatic widening. No new spelling for those markers was necessary on the two subsequent packets.

## Evidence

The [library](../../demos/kernels.rk) shrank from 31 to 29 tokens on both encodings with identical assembly across four targets. The [historical peer verifier](../../bench/peers/verify.py) checks exactly this source change and compares the new file with the old compiler's output. Independent reviewers identified the boundary and widening rules. The [tests](../../tests/test_extrema.py) cover names, precedence, arity, nesting, malformed and unused inputs, all widths, native code and limits just below the maximum. `min(x*x,65025)` on widened bytes compiles like `x*x`, including the direct kernels in [ADR-0064](0064-byte-energy.md). The bound does not apply to arbitrary u64 inputs. The [ledger](../LEDGER.md) records independent assembly comparisons.

## Consequences

The syntax adds two operations without a call ABI. Keep floats out until NaN, zero sign and rounding semantics have been evaluated. Standalone token savings depend on context. The blind transfer changed the guide and the grammar together, so its result cannot isolate either effect.
