# ADR-0048 — Choose compact ordered inputs for kernel research

Date 2026-12-17

Status Accepted

## Context

The [initial pilot](0046-syntax-trials.md) and [edit studies](0047-edit-syntax.md) separated declaration, expression and maintenance costs before API development. Agents need to deliver correct fast programs on the first attempt and preserve the caller when they change code.

## Decision

Close [#52](https://github.com/micksoudant/rillasm/issues/52) with the [syntax decision](../../bench/syntax/RESULTS.md) and update the [roadmap](../ROADMAP-1.2.md). Use compact ordered inputs plus explicit map or reduction for the next small-kernel research design. Start with infix and a short ternary in a mixed workload, retain postfix for batches, and keep the ordinary 1.1 control wherever direct evidence is missing. Require preserved types, operation and input order even for unused arguments. No production grammar change. Link the results from the main README.

## Alternatives

Universal postfix loses its advantage on the second tokenizer and on guided edits. Universal ternary lacks a direct cross-model handoff result. Bare expression replacement helped too little to justify a new editing service. General symbolic blocks failed the threshold on the streaming program. Human taste does not decide any of these outcomes.

## Evidence

All 24 final [guided authors](../../bench/syntax/guided/answers.json) passed all seven edits on their first submission. The [ledger](../LEDGER.md#guided-edit-replication) and [metrics](../../bench/syntax/guided/metrics.json) include both tokenizers and uncertainty. Independent reviewers checked the queue, implementation, results and failures. The separate recorder updated each wave. All four kernel archives and the module answers replayed on native x86-64 and emulated AArch64. The app study reproduced. Extend the offline evidence audit to verify assignments, costs, native outcomes, fallback, trial coverage, app totals and retained timing samples. The core suite has 147 passing tests. No missing packet is credited. Keep all earlier losing arms and trial limitations.

## Consequences

The [wider evaluation](https://github.com/micksoudant/rillasm/issues/46) stays open. Use genuinely new families and matched optimized peers, with longer edit sessions. Investigate operand ordering and predicate multiplication in the backend before attributing runtime gains to representation. Teach single-comparison selects and keep useful diagnostics. Avoid further tool expansion until larger tasks demonstrate a need. No changes to the compiler, installed skill, license or release.
