# ADR-0053 — Measure basic 2.0 optimization opportunities separately

Date 2026-12-17

Status Proposed

## Context

The owner set a tenfold stretch target for token efficiency, agent performance, build time and execution. Treat each as a separate question with measurements against a0cc8f6. Work relates to #46, #47 and #48.

## Decision

Freeze a [small authoring comparison](../../bench/author/README.md) before recruitment. Test the fixed byte stream interface as a leading map marker. Separately test direct byte emission, amortizing startup over independent commands and invariant reductions. Keep the 2.0 baseline available as a control.

## Alternatives

Further punctuation removal alone cannot remove the expression. Reusing compiled results can hide compilation costs. Test genuinely changed inputs and measure cold process startup. A faster kernel can leave end-to-end time dominated by I/O.

## Evidence

Pending. Preserve the full pilot including failures. Require independent expected outputs, target labels, raw timing and spread. Separate actual results from possible improvements.

## Consequences

The pilot cannot establish reliability on new task families. The wider evaluation stays open. Do not equate any single favorable ratio with overall performance.

### 2026-12-17 · First implementation and pilot

Implement `:=EXPR` with an implicit byte input x and output out. The [first pilot](../../bench/author/README.md) lost first-pass parity, 13/16 versus 16/16. Retain the candidate guide for testing only. Three drafts used unsupported integer division. One control author required a permission clarification. Retain that deviation and keep all drafts. Freeze this implementation for replay before investigating division.

The direct AVX2 backend now evaluates a [constant term](../../bench/invariant/README.md) once per unsigned reduction. For eligible standalone byte maps use direct SSE2 with checked register allocation, stack-free code and a Linux x86-64 read/write driver. Fall back to the portable path for unsupported operations. Batch mode amortizes CLI startup across independent file jobs. It cannot run programs. Test guard pages, numerical equivalence, partial blocks, I/O errors, batch failures and ABI checks. Fresh timing and further authoring evidence remain pending.

### 2026-12-17 · Resolve the missing operation

Add unsigned integer division and remainder by positive literals. This is general enough for quantization, extraction and bit splitting. Reject dynamic or zero divisors to keep lane expressions total and without traps. Lower powers of two to shifts or masks. Use GCC for other divisors. Test boundary divisors, masked high bits, ABI and fallback. Keep the original [failed pilot](../../bench/author/pilot.json) at 20eda46 separate from a compiler replay. Freeze a [new, text-only comparison](../../bench/author/transfer/README.md) using the same updated compiler in both arms before recruitment.
